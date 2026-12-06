"""Жөндеу құнын есептеу (таза функциялар, ДҚ-сыз тестіленеді)."""
from decimal import ROUND_HALF_UP, Decimal

URGENT_SURCHARGE = Decimal("0.20")  # шұғыл тапсырыс: жұмыс құнына +20 %


def money(value) -> Decimal:
    """Соманы 2 таңбаға дейін дөңгелектеу (теңгедегі тиын)."""
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def loyalty_discount(done_orders: int) -> Decimal:
    """Тұрақты клиентке жеңілдік: 5 тапсырыстан — 5 %, 10 тапсырыстан — 10 %."""
    if done_orders >= 10:
        return Decimal("0.10")
    if done_orders >= 5:
        return Decimal("0.05")
    return Decimal("0")


def calculate_cost(items, hourly_rate, urgent=False, done_orders=0, vat_rate="0.12"):
    """Тапсырыс құнын есептеу.

    items — тізім: {"norm_hours": ..., "qty": ..., "parts_cost": ...}
    жұмыс = норма-сағат * саны * шебердің сағаттық ставкасы
    шұғыл үстеме = жұмыс * 20 %
    жеңілдік = (жұмыс + үстеме + бөлшектер) * тұрақты клиент пайызы
    ҚҚС = (жеңілдіктен кейінгі сома) * ставка
    """
    rate = Decimal(str(hourly_rate))
    vat = Decimal(str(vat_rate))
    labor = Decimal("0")
    parts = Decimal("0")
    for it in items:
        qty = int(it["qty"])
        labor += Decimal(str(it["norm_hours"])) * qty * rate
        parts += Decimal(str(it.get("parts_cost", 0)))
    surcharge = labor * URGENT_SURCHARGE if urgent else Decimal("0")
    subtotal = labor + surcharge + parts
    discount_rate = loyalty_discount(done_orders)
    discount = subtotal * discount_rate
    net = subtotal - discount
    vat_amount = net * vat
    total = net + vat_amount
    return {
        "labor": float(money(labor)),
        "parts": float(money(parts)),
        "urgent_surcharge": float(money(surcharge)),
        "subtotal": float(money(subtotal)),
        "discount_rate": float(discount_rate),
        "discount": float(money(discount)),
        "vat_rate": float(vat),
        "vat": float(money(vat_amount)),
        "total": float(money(total)),
    }
