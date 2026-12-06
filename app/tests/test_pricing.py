import pytest

from pricing import calculate_cost, loyalty_discount


def item(hours, qty=1, parts=0):
    return {"norm_hours": hours, "qty": qty, "parts_cost": parts}


def test_simple_labor_with_vat():
    # 1 сағат * 5000 = 5000; ҚҚС 12 % = 600; барлығы 5600
    cost = calculate_cost([item(1.0)], 5000, vat_rate="0.12")
    assert cost["labor"] == 5000.0
    assert cost["vat"] == 600.0
    assert cost["total"] == 5600.0


def test_qty_and_parts():
    # 0.5 сағ * 2 дана * 5000 = 5000 жұмыс + 12000 бөлшек = 17000; ҚҚС 2040
    cost = calculate_cost([item(0.5, qty=2, parts=12000)], 5000, vat_rate="0.12")
    assert cost["labor"] == 5000.0
    assert cost["parts"] == 12000.0
    assert cost["total"] == 19040.0


def test_urgent_surcharge_only_on_labor():
    cost = calculate_cost([item(2.0, parts=10000)], 5000, urgent=True, vat_rate="0")
    assert cost["urgent_surcharge"] == 2000.0  # 10000 * 20 %
    assert cost["total"] == 22000.0


@pytest.mark.parametrize(
    "done,expected", [(0, 0), (4, 0), (5, 0.05), (9, 0.05), (10, 0.10), (50, 0.10)])
def test_loyalty_discount_levels(done, expected):
    assert float(loyalty_discount(done)) == expected


def test_discount_applied_before_vat():
    # 10000 жұмыс, 5 тапсырыс -> 5 % = 500; (9500) + ҚҚС 12 % = 10640
    cost = calculate_cost([item(2.0)], 5000, done_orders=5, vat_rate="0.12")
    assert cost["discount"] == 500.0
    assert cost["total"] == 10640.0


def test_empty_order_is_zero():
    assert calculate_cost([], 5000)["total"] == 0.0


def test_rounding_half_up():
    cost = calculate_cost([item(0.7)], 3333, vat_rate="0")  # 2333.1
    assert cost["total"] == 2333.10
