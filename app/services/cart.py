
import hashlib
import json
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.models import Cart, CartItem, Dish, User
from app.services.guardrails import validate_dish_for_user


def active_cart(db: Session, user: User) -> Cart:
    cart = db.scalar(
        select(Cart)
        .where(Cart.user_id == user.id, Cart.status == "ACTIVE")
        .options(selectinload(Cart.items))
    )
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def cart_view(db: Session, user: User) -> dict:
    cart = active_cart(db, user)
    lines, total = [], 0

    for item in cart.items:
        dish = db.get(Dish, item.dish_id)
        if not dish:
            continue

        subtotal = dish.price * item.quantity
        total += subtotal

        lines.append({
            "dish_id": dish.id,
            "name": dish.name,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal
        })

    return {"cart_id": cart.id, "items": lines, "total": total}


def fingerprint(view: dict) -> str:
    raw = json.dumps(
        view, sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(raw).hexdigest()


def add_item(db: Session, user: User, dish: Dish, quantity: int) -> dict:
    # Validate diet and allergens
    validate_dish_for_user(user, dish)

    cart = active_cart(db, user)

    # Calculate existing cart total
    current_total = 0

    for existing_item in cart.items:
        existing_dish = db.get(Dish, existing_item.dish_id)
        if existing_dish:
            current_total += existing_dish.price * existing_item.quantity

    # Calculate total after adding the requested quantity
    new_total = current_total + (dish.price * quantity)

    # Enforce user budget
    if new_total > user.default_budget:
        raise ValueError(
            f"Cart total Rs.{new_total} exceeds your budget "
            f"of Rs.{user.default_budget}."
        )

    # Add or update item
    item = next(
        (x for x in cart.items if x.dish_id == dish.id),
        None
    )

    if item:
        item.quantity += quantity
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=quantity
            )
        )

    db.commit()
    return cart_view(db, user)
