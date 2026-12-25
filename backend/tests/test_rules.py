import pytest

from voicefix.context import context
from voicefix.db import initialize
from voicefix.schemas import Item, Transaction
from voicefix.validator import issues

initialize()
ctx = context("C01")


def test_scope():
    assert len(ctx["orders"]) == 3
    assert "QB-2014" not in str(ctx)
    assert context("C02")["orders"][0]["order_id"] == "QB-2014"


@pytest.mark.parametrize("oid", ["QB-2014", "QB-1006", None])
def test_unknown(oid):
    assert issues(Transaction(intent="track_order", order_id=oid), ctx)


def test_excluded():
    assert issues(
        Transaction(
            intent="cancel_order", order_id="QB-1005", excluded_order_ids=["QB-1005"]
        ),
        ctx,
    )


@pytest.mark.parametrize(
    "change",
    [
        {"quantity": 0},
        {"quantity": -2},
        {"product_id": "bad"},
        {"size": "XX"},
        {"modifications": ["bad"]},
    ],
)
def test_items(change):
    item = Item(product_id="P1", quantity=2, size="Large", modifications=[])
    t = Transaction(intent="create_order", items=[item])
    assert not issues(t, ctx)
    t.items = [item.model_copy(update=change)]
    assert issues(t, ctx)


@pytest.mark.parametrize(
    "change",
    [
        {"quantity": 3},
        {"product_id": "P2"},
        {"modifications": ["No mayo"]},
        {"size": "Regular"},
    ],
)
def test_conflict(change):
    from voicefix.router import conflicts
    from voicefix.schemas import Candidate

    i = Item(product_id="P1", quantity=1, size="Large", modifications=[])
    t = Candidate(intent="create_order", items=[i])
    assert conflicts(t, t.model_copy(update={"items": [i.model_copy(update=change)]}))
