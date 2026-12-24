import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Dish, Restaurant, User
from app.routers import commerce
from app.schemas import AddCartIn


def test_order_above_limit_needs_both_confirmations():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with sessionmaker(bind=engine)() as db:
        user = User(
            email="a@b.test", password_hash="x", city="Bengaluru",
            diet="veg", allergens=[], default_budget=5000,
        )
        db.add_all([
            user,
            Restaurant(
                id="R1", name="R", city="Bengaluru", cuisine="Indian",
                rating=4.0, is_open=True, price_band=1,
                lat=0.0, lng=0.0, open_hours="09:00-23:00",
            ),
            Dish(
                id="D1", restaurant_id="R1", name="D", veg_type="veg",
                jain_friendly=False, spice_level=1, allergens=[],
                price=1100, prep_minutes=10, rating=4.0,
            ),
        ])
        db.commit()

        commerce.add_to_cart(AddCartIn(dish_id="D1", quantity=2), db, user)
        preview = commerce.preview_order(db, user)

        def place(**flags):
            data = commerce.PlaceOrderIn(
                confirmation_id=preview["confirmation_id"], **flags
            )
            return commerce.place_order(data, db, user)

        for flags in ({}, {"explicitly_confirmed": True}):
            with pytest.raises(HTTPException) as error:
                place(**flags)
            assert error.value.status_code == 403

        result = place(explicitly_confirmed=True, additional_confirmation=True)
        assert result["total"] == 2200
