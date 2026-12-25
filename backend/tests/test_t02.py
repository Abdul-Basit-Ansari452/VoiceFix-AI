import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from voicefix.context import context, customers
from voicefix.db import engine, initialize
from voicefix.models import Order, OrderItem
from voicefix.schemas import Item, Transaction
from voicefix.validator import issues


@pytest.fixture
def customer() -> dict:
    initialize()
    return context("C01")


def burger() -> Item:
    return Item(product_id="P1", quantity=1, size="Regular", modifications=["No mayo"])


def test_seed_is_repeatable_and_scoped(customer: dict) -> None:
    initialize()
    assert context("C01") == customer
    owners = {}
    for row in customers():
        cid = row["customer_id"]
        for order in context(cid)["orders"]:
            assert order["customer_id"] == cid
            oid = order["order_id"]
            assert oid not in owners
            owners[oid] = cid
            assert order["items"]
            assert all(i["order_id"] == oid for i in order["items"])
    with Session(engine) as db:
        assert owners == dict(
            db.execute(select(Order.order_id, Order.customer_id)).all()
        )
    assert len(owners) == 6


def test_unknown_customer() -> None:
    initialize()
    with pytest.raises(HTTPException) as error:
        context("C99")
    assert error.value.status_code == 404


def test_orphan_item_rejected(customer: dict) -> None:
    with Session(engine) as db, pytest.raises(IntegrityError):
        db.add(OrderItem(order_id="QB-9999", **burger().model_dump()))
        db.flush()


@pytest.mark.parametrize(
    "intent", ["track_order", "cancel_order", "modify_order", "request_refund"]
)
@pytest.mark.parametrize("oid", [None, "", "  ", "QB-1006", "QB-3021", "QB-2015"])
def test_existing_order_requires_owned_id(
    customer: dict, intent: str, oid: str | None
) -> None:
    items = [burger()] if intent == "modify_order" else []
    assert issues(Transaction(intent=intent, order_id=oid, items=items), customer)


def test_mixed_context_cannot_grant_access(customer: dict) -> None:
    customer["orders"].extend(context("C03")["orders"])
    tx = Transaction(intent="cancel_order", order_id="QB-3021")
    assert issues(tx, customer) == ["unknown order ID"]


def test_missing_write_policy_fails_closed(customer: dict) -> None:
    tx = Transaction(intent="cancel_order", order_id="QB-1005")
    assert not issues(tx, customer)
    del customer["policies"]["cancel_order"]
    assert issues(tx, customer)


@pytest.mark.parametrize("quantity", [True, 1.5, "2"])
def test_strict_quantity(quantity: object) -> None:
    with pytest.raises(ValidationError):
        Item.model_validate({**burger().model_dump(), "quantity": quantity})
    item = burger()
    with pytest.raises(ValidationError):
        item.quantity = quantity


@pytest.mark.parametrize("quantity", [None, -1, 0, True, 1.5])
def test_invalid_second_item(customer: dict, quantity: object) -> None:
    tx = Transaction(intent="create_order", items=[burger()])
    assert not issues(tx, customer)
    tx.items.append(burger().model_copy(update={"quantity": quantity}))
    assert "invalid quantity" in issues(tx, customer)


@pytest.mark.parametrize("intent", ["create_order", "modify_order"])
def test_product_specific_options(customer: dict, intent: str) -> None:
    tx = Transaction(
        intent=intent,
        order_id="QB-1005" if intent == "modify_order" else None,
        items=[burger()],
    )
    assert not issues(tx, customer)
    tx.items[0].modifications = ["No onions"]
    assert "invalid modifications" in issues(tx, customer)
