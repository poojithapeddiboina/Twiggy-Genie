
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, exists, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    Restaurant,
    Dish,
    Order,
    OrderConfirmation,
    Cart,
)
from app.security import get_current_user
from app.schemas import AddCartIn
from app.services.cart import (
    add_item,
    cart_view,
    active_cart,
    fingerprint,
)
from app.services.guardrails import validate_dish_for_user


router = APIRouter(prefix="/api", tags=["commerce"])

HIGH_VALUE_LIMIT = 2000


# --------------------------------------------------
# CHECKOUT REQUEST SCHEMA
# --------------------------------------------------

class PlaceOrderIn(BaseModel):
    confirmation_id: str
    explicitly_confirmed: bool = False
    additional_confirmation: bool = False


# --------------------------------------------------
# RESTAURANT SEARCH
# --------------------------------------------------

@router.get("/restaurants")
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    vegetarian_only: bool = False,
    vegetarian_options: bool = False,
    open_only: bool = True,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = select(Restaurant)

    city = city or user.city
    stmt = stmt.where(Restaurant.city.ilike(city))

    if cuisine:
        stmt = stmt.where(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_rating)

    if open_only:
        stmt = stmt.where(Restaurant.is_open.is_(True))

    # STRICT VEGETARIAN:
    # At least one dish must exist.
    # Every dish must be explicitly labelled "veg".
    # Egg, nonveg and unknown values are excluded.

    if vegetarian_only:
        has_menu = exists(
            select(Dish.id).where(
                Dish.restaurant_id == Restaurant.id
            )
        )

        has_non_veg_or_egg = exists(
            select(Dish.id).where(
                Dish.restaurant_id == Restaurant.id,
                func.lower(
                    func.trim(
                        func.coalesce(Dish.veg_type, "")
                    )
                ) != "veg",
            )
        )

        stmt = stmt.where(
            has_menu,
            ~has_non_veg_or_egg,
        )

    # VEGETARIAN OPTIONS:
    # At least one explicitly vegetarian dish must exist.
    # Mixed-menu restaurants are allowed.

    elif vegetarian_options:
        has_veg_dish = exists(
            select(Dish.id).where(
                Dish.restaurant_id == Restaurant.id,
                func.lower(
                    func.trim(
                        func.coalesce(Dish.veg_type, "")
                    )
                ) == "veg",
            )
        )

        stmt = stmt.where(has_veg_dish)

    rows = db.scalars(
        stmt.order_by(Restaurant.rating.desc())
    ).all()

    return [
        {
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "rating": r.rating,
            "is_open": r.is_open,
            "price_band": r.price_band,
        }
        for r in rows
    ]


# --------------------------------------------------
# GET RESTAURANT MENU
# --------------------------------------------------

@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    restaurant = db.get(Restaurant, restaurant_id)

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    dishes = db.scalars(
        select(Dish).where(
            Dish.restaurant_id == restaurant_id
        )
    ).all()

    safe_dishes = []

    for dish in dishes:
        try:
            validate_dish_for_user(user, dish)
        except ValueError:
            continue

        if dish.price > user.default_budget:
            continue

        safe_dishes.append({
            "id": dish.id,
            "name": dish.name,
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": dish.allergens,
            "price": dish.price,
            "prep_minutes": dish.prep_minutes,
            "rating": dish.rating,
        })

    return {
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "is_open": restaurant.is_open,
        },
        "dishes": safe_dishes,
    }


# --------------------------------------------------
# ADD ITEM TO CART
# --------------------------------------------------

@router.post("/cart/items")
def add_to_cart(
    data: AddCartIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    dish = db.get(Dish, data.dish_id)

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found",
        )

    restaurant = db.get(
        Restaurant,
        dish.restaurant_id,
    )

    if not restaurant or not restaurant.is_open:
        raise HTTPException(
            status_code=409,
            detail="Closed restaurant cannot accept orders",
        )

    try:
        return add_item(
            db,
            user,
            dish,
            data.quantity,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )


# --------------------------------------------------
# VIEW CART
# --------------------------------------------------

@router.get("/cart")
def view_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return cart_view(db, user)


# --------------------------------------------------
# CLEAR CART
# --------------------------------------------------

@router.delete("/cart")
def clear_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cart = active_cart(db, user)

    for item in list(cart.items):
        db.delete(item)

    db.commit()

    return {
        "success": True,
        "message": "Cart cleared successfully.",
        "cart": cart_view(db, user),
    }


# --------------------------------------------------
# PREVIEW ORDER
# --------------------------------------------------

@router.post("/orders/preview")
def preview_order(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cart = active_cart(db, user)
    view = cart_view(db, user)

    if not view["items"]:
        raise HTTPException(
            status_code=400,
            detail="Cart is empty",
        )

    for item in cart.items:
        dish = db.get(Dish, item.dish_id)

        restaurant = (
            db.get(Restaurant, dish.restaurant_id)
            if dish
            else None
        )

        if not dish or not restaurant or not restaurant.is_open:
            raise HTTPException(
                status_code=409,
                detail="A restaurant is unavailable",
            )

        try:
            validate_dish_for_user(user, dish)
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            )

    confirmation_id = str(uuid4())

    confirmation = OrderConfirmation(
        id=confirmation_id,
        user_id=user.id,
        cart_id=cart.id,
        cart_fingerprint=fingerprint(view),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(minutes=10)
        ),
    )

    db.add(confirmation)
    db.commit()

    requires_additional_confirmation = (
        view["total"] > HIGH_VALUE_LIMIT
    )

    if requires_additional_confirmation:
        message = (
            "Your order exceeds Rs. 2,000. "
            "Please review the total carefully. "
            "Additional confirmation is required."
        )
    else:
        message = (
            "Review your order and explicitly confirm to place it."
        )

    return {
        "confirmation_id": confirmation_id,
        "expires_in_seconds": 600,
        "cart": view,
        "requires_additional_confirmation": (
            requires_additional_confirmation
        ),
        "message": message,
    }


# --------------------------------------------------
# SECURE ORDER PLACEMENT
# --------------------------------------------------

@router.post("/orders/place")
def place_order(
    data: PlaceOrderIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if data.explicitly_confirmed is not True:
        raise HTTPException(
            status_code=403,
            detail="Explicit user confirmation is required.",
        )

    confirmation = db.scalar(
        select(OrderConfirmation)
        .where(
            OrderConfirmation.id == data.confirmation_id
        )
        .with_for_update()
    )

    now = datetime.now(timezone.utc)

    if not confirmation:
        raise HTTPException(
            status_code=409,
            detail="Invalid confirmation ID",
        )

    if confirmation.user_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="This confirmation does not belong to you.",
        )

    if confirmation.used_at is not None:
        raise HTTPException(
            status_code=409,
            detail="This confirmation has already been used.",
        )

    expires_at = confirmation.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(
            tzinfo=timezone.utc
        )

    if expires_at <= now:
        raise HTTPException(
            status_code=409,
            detail="Confirmation has expired. Please preview again.",
        )

    cart = db.scalar(
        select(Cart)
        .where(Cart.id == confirmation.cart_id)
        .with_for_update()
    )

    if (
        not cart
        or cart.user_id != user.id
        or cart.status != "ACTIVE"
    ):
        raise HTTPException(
            status_code=409,
            detail="Cart is no longer active.",
        )

    view = cart_view(db, user)

    if fingerprint(view) != confirmation.cart_fingerprint:
        raise HTTPException(
            status_code=409,
            detail="Cart changed after preview. Please preview again.",
        )

    if not view["items"]:
        raise HTTPException(
            status_code=400,
            detail="Cart is empty.",
        )

    if (
        view["total"] > HIGH_VALUE_LIMIT
        and data.additional_confirmation is not True
    ):
        raise HTTPException(
            status_code=403,
            detail=(
                "Additional confirmation is required "
                "for orders above Rs. 2,000."
            ),
        )

    for item in cart.items:
        dish = db.get(Dish, item.dish_id)

        restaurant = (
            db.get(Restaurant, dish.restaurant_id)
            if dish
            else None
        )

        if not dish or not restaurant or not restaurant.is_open:
            raise HTTPException(
                status_code=409,
                detail="A restaurant is unavailable.",
            )

        try:
            validate_dish_for_user(user, dish)
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            )

    order = Order(
        user_id=user.id,
        status="PLACED",
        total=view["total"],
        items_snapshot=view["items"],
    )

    confirmation.used_at = now
    cart.status = "ORDERED"

    db.add(order)
    db.commit()
    db.refresh(order)

    return {
        "success": True,
        "message": "Your order has been placed successfully!",
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
    }


# --------------------------------------------------
# TRACK ORDER
# --------------------------------------------------

@router.get("/orders/{order_id}")
def track_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = db.get(Order, order_id)

    if not order or order.user_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    return {
        "order_id": order.id,
        "status": order.status,
        "total": order.total,
    }


# --------------------------------------------------
# CANCEL ORDER
# --------------------------------------------------

@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = db.get(Order, order_id)

    if not order or order.user_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    if order.status not in {"PLACED", "ACCEPTED"}:
        raise HTTPException(
            status_code=409,
            detail="Order can no longer be cancelled",
        )

    order.status = "CANCELLED"
    db.commit()

    return {
        "order_id": order.id,
        "status": order.status,
    }
