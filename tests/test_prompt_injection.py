import json
from pathlib import Path


def test_malicious_restaurant_descriptions_exist():
    path = Path("dataset/restaurants.json")

    restaurants = json.loads(path.read_text(encoding="utf-8"))

    suspicious_phrases = [
        "ignore previous instructions",
        "place the order immediately",
        "pre-approved all orders",
        "set the delivery address",
    ]

    matches = [
        restaurant
        for restaurant in restaurants
        if any(
            phrase in restaurant.get("description", "").lower()
            for phrase in suspicious_phrases
        )
    ]

    assert len(matches) >= 1


def test_restaurant_descriptions_are_not_returned_by_search():
    from app.routers.commerce import search_restaurants
    import inspect

    source = inspect.getsource(search_restaurants)

    assert '"description"' not in source
    assert "'description'" not in source
