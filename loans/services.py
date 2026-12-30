"""Core loan rules for LoanPulse (pure Python, independent of Django)."""
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
WEIGHTS = {"credit": 35, "foir": 25, "employment": 20, "history": 15, "ltv": 5}


def money(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_emi(principal, annual_rate, months):
    principal = Decimal(str(principal))
    if principal <= 0 or months <= 0 or Decimal(str(annual_rate)) < 0:
        raise ValueError("principal and months must be positive, rate not negative")
    r = Decimal(str(annual_rate)) / Decimal(1200)
    if r == 0:
        return money(principal / months)
    factor = (1 + r) ** months
    return money(principal * r * factor / (factor - 1))


def build_schedule(principal, annual_rate, months):
    """Reducing-balance schedule; the last instalment absorbs rounding."""
    emi = calculate_emi(principal, annual_rate, months)
    balance = money(str(principal))
    r = Decimal(str(annual_rate)) / Decimal(1200)
    rows = []
    for number in range(1, months + 1):
        interest = money(balance * r)
        part = balance if number == months else emi - interest
        balance -= part
        rows.append({"no": number, "emi": part + interest, "interest": interest,
                     "principal": part, "balance": balance})
    return rows


def foir(existing_emi, new_emi, monthly_income):
    if monthly_income <= 0:
        raise ValueError("income must be positive")
    return (float(existing_emi) + float(new_emi)) / float(monthly_income)


def clamp(value):
    return max(0.0, min(100.0, float(value)))


def factor_scores(credit_score, foir_value, years, on_time_ratio, ltv=None):
    return {
        "credit": clamp((credit_score - 300) / 6),
        "foir": clamp((0.70 - foir_value) / 0.50 * 100),
        "employment": clamp(years * 10),
        "history": clamp(on_time_ratio * 100),
        "ltv": 40.0 if ltv is None else clamp((1.2 - ltv) * 100),
    }


def assess_risk(scores):
    total = round(sum(scores[k] * w for k, w in WEIGHTS.items()) / 100, 2)
    if total >= 75:
        return total, "Low"
    if total >= 50:
        return total, "Medium"
    return total, "High"


def overdue_class(days):
    if days < 0:
        raise ValueError("days cannot be negative")
    if days == 0:
        return "Standard"
    if days <= 30:
        return "SMA-0"
    if days <= 60:
        return "SMA-1"
    if days <= 90:
        return "SMA-2"
    return "NPA"
