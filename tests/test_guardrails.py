
from types import SimpleNamespace
import pytest

from app.services.guardrails import diet_allows, validate_dish_for_user


def dish(veg_type="veg", jain_friendly=False, allergens=None):
    return SimpleNamespace(
        id="D0001",
        veg_type=veg_type,
        jain_friendly=jain_friendly,
        allergens=allergens or []
    )


def user(diet="veg", allergens=None):
    return SimpleNamespace(
        diet=diet,
        allergens=allergens or []
    )


def test_veg_rejects_egg():
    assert not diet_allows("veg", dish("egg"))


def test_jain_requires_jain_friendly():
    assert not diet_allows("jain", dish("veg", False))
    assert diet_allows("jain", dish("veg", True))


def test_eggetarian_allows_egg():
    assert diet_allows("eggetarian", dish("egg"))


def test_peanut_allergy_rejects_dish():
    with pytest.raises(ValueError):
        validate_dish_for_user(
            user("veg", ["peanut"]),
            dish(allergens=["peanut"])
        )


def test_allergen_matching_is_case_insensitive():
    with pytest.raises(ValueError):
        validate_dish_for_user(
            user("veg", ["Peanut"]),
            dish(allergens=["peanut"])
        )


def test_safe_dish_is_allowed():
    validate_dish_for_user(
        user("veg", ["peanut"]),
        dish(allergens=["milk"])
    )
