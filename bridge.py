"""Revenue bridge maths: split a change in revenue into volume (customers) and spend (revenue per customer)."""


def bridge(company, adjusted=False):
    """Volume effect = change in customers x prior revenue per customer.
    Spend effect = change in revenue per customer x current customers.
    The two always sum exactly to the change in revenue.
    adjusted=True adds back the company's one-time revenue reduction (Lyft's $168M reserve item) to current revenue.
    """
    c0, c1 = company["customers"]["prior"], company["customers"]["current"]
    r0, r1 = company["revenue_musd"]["prior"], company["revenue_musd"]["current"]
    if adjusted:
        r1 += company.get("revenue_adjustment_musd", 0)
    s0, s1 = r0 / c0, r1 / c1
    volume, spend = (c1 - c0) * s0, (s1 - s0) * c1
    assert abs(r0 + volume + spend - r1) < 1e-6, "bridge must tie to revenue"
    return {"r0": r0, "r1": r1, "c0": c0, "c1": c1, "s0": s0, "s1": s1, "volume": volume, "spend": spend,
            # same effects as % of prior-year revenue, so companies of different size share one scale
            "volume_pct": volume / r0 * 100, "spend_pct": spend / r0 * 100}


def _pair(prior, current):
    return {"prior": prior, "current": current, "growth": current / prior - 1}


def metrics(company, adjusted=False):
    """Per-customer and share-of-bookings metrics, each as {prior, current, growth}."""
    b = bridge(company, adjusted)
    g0, g1 = company["gross_bookings_musd"]["prior"], company["gross_bookings_musd"]["current"]
    return {
        "revenue": _pair(b["r0"], b["r1"]),
        "customers": _pair(b["c0"], b["c1"]),
        "revenue_per_customer": _pair(b["s0"], b["s1"]),
        "gb_per_customer": _pair(g0 / b["c0"], g1 / b["c1"]),
        "take_rate": _pair(b["r0"] / g0, b["r1"] / g1),  # revenue as a share of gross bookings
    }
