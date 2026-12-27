
from sqlalchemy import (
    create_engine,
    select,
    exists,
    func,
)
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Restaurant, Dish


def create_test_database():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine


def search_restaurants(db, vegetarian_only=False, vegetarian_options=False):
    stmt = select(Restaurant)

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

        stmt = stmt.where(has_menu, ~has_non_veg_or_egg)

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

    return db.scalars(stmt).all()


def add_restaurant(db, restaurant_id, name):
    restaurant = Restaurant(
        id=restaurant_id,
        name=name,
        city="Bengaluru",
        cuisine="Indian",
        description="Test restaurant",
        lat=12.97,
        lng=77.59,
        rating=4.5,
        open_hours="10:00-23:00",
        is_open=True,
        price_band=2,
    )
    db.add(restaurant)


def add_dish(db, dish_id, restaurant_id, veg_type):
    dish = Dish(
        id=dish_id,
        restaurant_id=restaurant_id,
        name=f"Test Dish {dish_id}",
        veg_type=veg_type,
        jain_friendly=False,
        spice_level=2,
        allergens=[],
        price=150,
        prep_minutes=10,
        rating=4.0,
    )
    db.add(dish)


def test_strict_vegetarian_and_vegetarian_options():
    engine = create_test_database()

    try:
        with Session(engine) as db:
            # Restaurant with only vegetarian dishes
            add_restaurant(db, "RTEST01", "Pure Veg Test Kitchen")
            add_dish(db, "DTEST01", "RTEST01", "veg")
            add_dish(db, "DTEST02", "RTEST01", "veg")

            # Restaurant with vegetarian and non-vegetarian dishes
            add_restaurant(db, "RTEST02", "Mixed Menu Test Kitchen")
            add_dish(db, "DTEST03", "RTEST02", "veg")
            add_dish(db, "DTEST04", "RTEST02", "nonveg")

            # Restaurant with egg dishes only
            add_restaurant(db, "RTEST03", "Egg Test Kitchen")
            add_dish(db, "DTEST05", "RTEST03", "egg")

            db.commit()

            strict_results = search_restaurants(
                db,
                vegetarian_only=True,
            )
            strict_ids = {r.id for r in strict_results}

            assert strict_ids == {"RTEST01"}

            options_results = search_restaurants(
                db,
                vegetarian_options=True,
            )
            options_ids = {r.id for r in options_results}

            assert options_ids == {"RTEST01", "RTEST02"}

    finally:
        engine.dispose()
