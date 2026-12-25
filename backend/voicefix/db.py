import json
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import ConnectionPoolEntry, StaticPool

from .config import settings
from .models import Base, Customer, Order, OrderItem, Policy, Product

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
    **({"poolclass": StaticPool} if ":memory:" in settings.database_url else {}),
)


@event.listens_for(engine, "connect")
def enable_foreign_keys(
    connection: sqlite3.Connection, _entry: ConnectionPoolEntry
) -> None:
    connection.execute("PRAGMA foreign_keys=ON")


def initialize() -> None:
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if db.scalar(select(Customer)):
            return
        data = json.loads(
            (Path(__file__).parents[2] / "data/fixture.json").read_text(
                encoding="utf-8"
            )
        )
        for cid, name in data["customers"]:
            db.add(Customer(customer_id=cid, name=name))
        sizes = {}
        for pid, name, price, aliases, options, mods in data["products"]:
            sizes[pid] = options[0]
            db.add(
                Product(
                    product_id=pid,
                    name=name,
                    price=price,
                    aliases=aliases,
                    available_sizes=options,
                    available_modifications=mods,
                )
            )
        # Insert each parent group before its dependents in the same transaction.
        db.flush()
        for oid, cid, date, status, _, _ in data["orders"]:
            db.add(Order(order_id=oid, customer_id=cid, placed_on=date, status=status))
        db.flush()
        for oid, _, _, _, pid, q in data["orders"]:
            db.add(
                OrderItem(
                    order_id=oid,
                    product_id=pid,
                    quantity=q,
                    size=sizes[pid],
                    modifications=[],
                )
            )
        for action, statuses in data["policies"].items():
            db.add(Policy(intent=action, statuses=statuses))
        db.commit()
