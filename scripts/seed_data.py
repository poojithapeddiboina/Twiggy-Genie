
import json
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import Base, engine
from app.models import Restaurant, Dish

DATA = Path(__file__).resolve().parents[1] / "dataset"
BATCH_SIZE = 500


def bulk_insert(connection, model, rows):
    if not rows:
        return

    table = model.__table__
    statement = pg_insert(table).on_conflict_do_nothing(
        index_elements=["id"]
    )

    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start:start + BATCH_SIZE]
        connection.execute(statement, batch)


def main():
    Base.metadata.create_all(bind=engine)

    restaurants = json.loads(
        (DATA / "restaurants.json").read_text(encoding="utf-8")
    )
    dishes = json.loads(
        (DATA / "dishes.json").read_text(encoding="utf-8")
    )

    with engine.begin() as connection:
        bulk_insert(connection, Restaurant, restaurants)
        print(f"Restaurants processed: {len(restaurants)}")

        bulk_insert(connection, Dish, dishes)
        print(f"Dishes processed: {len(dishes)}")

    print("Seed completed successfully!")


if __name__ == "__main__":
    main()
