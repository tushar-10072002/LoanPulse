from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import workflow
from .forms import ApplicationForm, AssessForm, DecisionForm, PaymentForm
from .models import Instalment, LoanApplication, Notification
from .services import overdue_class

STAFF_ROLES = ("officer", "risk", "finance")


def roles(user):
    if user.is_superuser:
        return set(STAFF_ROLES)
    return set(user.groups.values_list("name", flat=True)) & set(STAFF_ROLES)


def visible_to(user):
    """Staff see all applications. A borrower sees only his or her own."""
    queryset = LoanApplication.objects.select_related("product", "borrower")
    return queryset if roles(user) else queryset.filter(borrower=user)


@login_required
def home(request):
    return render(request, "loans/home.html", {
        "applications": visible_to(request.user),
        "notifications": Notification.objects.filter(user=request.user)[:8],
        "is_staff_role": bool(roles(request.user)),
    })


@login_required
def apply(request):
    form = ApplicationForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        application = form.save(commit=False)
        application.borrower = request.user
        application.save()
        workflow.notify(request.user, f"Application #{application.pk}: submitted")
        return redirect("detail", pk=application.pk)
    return render(request, "loans/apply.html", {"form": form})


@login_required
def detail(request, pk):
    application = get_object_or_404(visible_to(request.user), pk=pk)
    today = timezone.localdate()
    schedule = [(i, overdue_class((today - i.due_date).days) if i.due > 0 and i.due_date < today else "")
                for i in application.instalments.all()]
    mine = roles(request.user)
    status = application.status
    return render(request, "loans/detail.html", {
        "application": application, "schedule": schedule,
        "assess_form": AssessForm() if status == "SUBMITTED" and "officer" in mine else None,
        "decision_form": DecisionForm() if status == "ASSESSED" and "risk" in mine else None,
        "can_disburse": status == "APPROVED" and "finance" in mine,
        "payment_form": PaymentForm() if status == "DISBURSED" and (
            application.borrower_id == request.user.id or "finance" in mine) else None,
    })


@login_required
@require_POST
def action(request, pk, name):
    application = get_object_or_404(visible_to(request.user), pk=pk)
    needed = {"assess": "officer", "decide": "risk", "disburse": "finance"}.get(name)
    if needed and needed not in roles(request.user):
        raise PermissionDenied
    # Nobody may verify, approve or disburse his or her own loan.
    if needed and application.borrower_id == request.user.id:
        raise PermissionDenied
    if name == "pay" and application.borrower_id != request.user.id and "finance" not in roles(request.user):
        raise PermissionDenied
    try:
        if name == "assess":
            form = AssessForm(request.POST)
            if not form.is_valid():
                raise workflow.WorkflowError(form.errors.as_text())
            workflow.assess(pk, request.user, **form.cleaned_data)
        elif name == "decide":
            form = DecisionForm(request.POST)
            if not form.is_valid():
                raise workflow.WorkflowError("Remarks are required.")
            workflow.decide(pk, request.user, request.POST.get("choice") == "approve",
                            form.cleaned_data["remarks"])
        elif name == "disburse":
            workflow.disburse(pk, request.user)
        elif name == "pay":
            form = PaymentForm(request.POST)
            if not form.is_valid():
                raise workflow.WorkflowError(form.errors.as_text())
            workflow.pay(pk, request.user, **form.cleaned_data)
        else:
            raise workflow.WorkflowError("Unknown action.")
        messages.success(request, "Saved.")
    except workflow.WorkflowError as error:
        messages.error(request, str(error))
    return redirect("detail", pk=pk)


@login_required
def overdue_report(request):
    if not roles(request.user):
        raise PermissionDenied
    today = timezone.localdate()
    late = Instalment.objects.filter(due_date__lt=today).select_related("application__borrower")
    rows = [(i, (today - i.due_date).days, overdue_class((today - i.due_date).days))
            for i in late if i.due > 0]
    return render(request, "loans/overdue.html", {"rows": rows})
