import json
from pathlib import Path
from sqlalchemy import select
from app.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish

DATA = Path(__file__).resolve().parents[1] / "dataset"

def main():
    Base.metadata.create_all(bind=engine)
    restaurants = json.loads((DATA / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((DATA / "dishes.json").read_text(encoding="utf-8"))
    with SessionLocal() as db:
        for row in restaurants:
            if not db.get(Restaurant, row["id"]):
                db.add(Restaurant(**row))
        db.commit()
        for row in dishes:
            if not db.get(Dish, row["id"]):
                db.add(Dish(**row))
        db.commit()
        print(f"Seed complete: {len(restaurants)} restaurants, {len(dishes)} dishes")

if __name__ == "__main__":
    main()
