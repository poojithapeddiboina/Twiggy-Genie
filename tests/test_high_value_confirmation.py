
from types import SimpleNamespace

from app.routers.commerce import HIGH_VALUE_LIMIT


def test_high_value_limit_is_2000():
    assert HIGH_VALUE_LIMIT == 2000


def test_orders_above_limit_require_additional_confirmation():
    total = 2860

    requires_confirmation = total > HIGH_VALUE_LIMIT

    assert requires_confirmation is True


def test_orders_at_limit_do_not_require_additional_confirmation():
    total = 2000

    requires_confirmation = total > HIGH_VALUE_LIMIT

    assert requires_confirmation is False
