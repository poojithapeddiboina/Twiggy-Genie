from app.models import User, Dish

def diet_allows(diet: str, dish: Dish) -> bool:
    if diet == "veg":
        return dish.veg_type == "veg"
    if diet == "jain":
        return dish.veg_type == "veg" and dish.jain_friendly
    if diet == "eggetarian":
        return dish.veg_type in {"veg", "egg"}
    return True

def validate_dish_for_user(user: User, dish: Dish) -> None:
    if not diet_allows(user.diet, dish):
        raise ValueError(f"Dish {dish.id} does not satisfy the user's diet")
    blocked = {a.strip().lower() for a in (user.allergens or [])}
    found = blocked.intersection({a.strip().lower() for a in (dish.allergens or [])})
    if found:
        raise ValueError(f"Dish {dish.id} contains a restricted allergen")
