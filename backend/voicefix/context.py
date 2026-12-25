from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import engine
from .models import Base, Customer, Order, OrderItem, Policy, Product


def fields(row: Base) -> dict:
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def context(cid: str) -> dict:
    with Session(engine) as db:
        if not db.get(Customer, cid):
            raise HTTPException(404, "Unknown demo customer")
        orders: dict[str, dict] = {}
        query = (
            select(Order, OrderItem)
            .outerjoin(OrderItem, OrderItem.order_id == Order.order_id)
            .where(Order.customer_id == cid)
            .order_by(Order.placed_on.desc(), Order.order_id, OrderItem.id)
        )
        for order, item in db.execute(query):
            if order.order_id not in orders:
                orders[order.order_id] = {**fields(order), "items": []}
            if item is not None:
                orders[order.order_id]["items"].append(fields(item))
        return {
            "customer_id": cid,
            "orders": list(orders.values()),
            "products": [fields(p) for p in db.scalars(select(Product))],
            "policies": {p.intent: p.statuses for p in db.scalars(select(Policy))},
        }


def customers() -> list:
    with Session(engine) as db:
        return [fields(c) for c in db.scalars(select(Customer))]
