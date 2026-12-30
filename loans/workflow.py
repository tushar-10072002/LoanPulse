"""State changes of a loan. Every function that moves money runs in one transaction."""
import calendar
from datetime import date
from decimal import Decimal

from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import AuditLog, Instalment, LoanApplication, Notification, Payment
from .services import assess_risk, build_schedule, calculate_emi, factor_scores, foir


class WorkflowError(Exception):
    pass


def notify(user, message):
    Notification.objects.create(user=user, message=message)
    if user.email:
        send_mail("LoanPulse", message, None, [user.email])


def add_months(start, count):
    month = start.month - 1 + count
    year, month = start.year + month // 12, month % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def _lock(pk, expected):
    application = LoanApplication.objects.select_for_update().get(pk=pk)
    if application.status != expected:
        raise WorkflowError(f"Action not allowed while status is {application.get_status_display()}.")
    return application


def _log(user, application, action):
    AuditLog.objects.create(user=user, application=application, action=action)
    notify(application.borrower, f"Application #{application.pk}: {action}")


@transaction.atomic
def assess(pk, user, credit_score, employment_years, on_time_ratio):
    app = _lock(pk, LoanApplication.Status.SUBMITTED)
    emi = calculate_emi(app.amount, app.product.annual_rate, app.tenure)
    ratio = foir(app.existing_emi, emi, app.monthly_income)
    ltv = float(app.amount / app.collateral_value) if app.collateral_value else None
    score, category = assess_risk(
        factor_scores(credit_score, ratio, float(employment_years), float(on_time_ratio), ltv))
    app.risk_score, app.risk_category = Decimal(str(score)), category
    app.status = LoanApplication.Status.ASSESSED
    app.save()
    _log(user, app, f"documents verified, risk {category} ({score})")


@transaction.atomic
def decide(pk, user, approve, remarks):
    app = _lock(pk, LoanApplication.Status.ASSESSED)
    app.status = LoanApplication.Status.APPROVED if approve else LoanApplication.Status.REJECTED
    app.remarks = remarks
    app.save()
    _log(user, app, "approved" if approve else "rejected")


@transaction.atomic
def disburse(pk, user):
    app = _lock(pk, LoanApplication.Status.APPROVED)
    today = timezone.localdate()
    Instalment.objects.bulk_create([
        Instalment(application=app, seq=row["no"], amount=row["emi"],
                   due_date=add_months(today, row["no"]))
        for row in build_schedule(app.amount, app.product.annual_rate, app.tenure)])
    app.status = LoanApplication.Status.DISBURSED
    app.save()
    _log(user, app, "amount disbursed (simulated)")


@transaction.atomic
def pay(pk, user, amount, reference_no):
    app = _lock(pk, LoanApplication.Status.DISBURSED)
    pending = [i for i in app.instalments.all() if i.due > 0]
    outstanding = sum((i.due for i in pending), Decimal("0"))
    if amount <= 0 or amount > outstanding:
        raise WorkflowError(f"Amount must be above 0 and at most {outstanding}.")
    if Payment.objects.filter(reference_no=reference_no).exists():
        raise WorkflowError("This reference number is already used.")
    Payment.objects.create(application=app, amount=amount, reference_no=reference_no)
    left = amount
    for item in pending:
        part = min(left, item.due)
        item.paid += part
        item.save()
        left -= part
        if left == 0:
            break
    if amount == outstanding:
        app.status = LoanApplication.Status.CLOSED
        app.save()
    _log(user, app, f"payment of Rs. {amount} received")
