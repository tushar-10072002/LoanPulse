from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models


def validate_size(file):
    if file.size > 2 * 1024 * 1024:
        raise ValidationError("File must be 2 MB or smaller.")


class LoanProduct(models.Model):
    name = models.CharField(max_length=60, unique=True)
    annual_rate = models.DecimalField(max_digits=5, decimal_places=2)
    min_amount = models.DecimalField(max_digits=12, decimal_places=2)
    max_amount = models.DecimalField(max_digits=12, decimal_places=2)
    max_tenure = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.name} ({self.annual_rate}%)"


class LoanApplication(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        ASSESSED = "ASSESSED", "Verified and assessed"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        DISBURSED = "DISBURSED", "Disbursed"
        CLOSED = "CLOSED", "Closed"

    borrower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    product = models.ForeignKey(LoanProduct, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(1)])
    tenure = models.PositiveIntegerField("Tenure (months)", validators=[MinValueValidator(1)])
    monthly_income = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(1)])
    existing_emi = models.DecimalField(max_digits=12, decimal_places=2, default=0,
                                       validators=[MinValueValidator(0)])
    collateral_value = models.DecimalField(max_digits=12, decimal_places=2, default=0,
                                           validators=[MinValueValidator(0)])
    document = models.FileField(upload_to="documents/", validators=[
        FileExtensionValidator(["pdf", "jpg", "jpeg", "png"]), validate_size])
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SUBMITTED)
    risk_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    risk_category = models.CharField(max_length=10, blank=True)
    remarks = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"Application #{self.pk}"


class Instalment(models.Model):
    application = models.ForeignKey(LoanApplication, on_delete=models.CASCADE, related_name="instalments")
    seq = models.PositiveIntegerField()
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ["seq"]
        constraints = [models.UniqueConstraint(fields=["application", "seq"], name="uniq_instalment")]

    @property
    def due(self):
        return self.amount - self.paid


class Payment(models.Model):
    application = models.ForeignKey(LoanApplication, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reference_no = models.CharField(max_length=40, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.CharField(max_length=250)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    application = models.ForeignKey(LoanApplication, on_delete=models.CASCADE)
    action = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
