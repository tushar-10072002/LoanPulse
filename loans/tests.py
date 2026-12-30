from decimal import Decimal

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import LoanApplication, LoanProduct
from .services import calculate_emi


@override_settings(MEDIA_ROOT="test_media")
class LoanFlowTests(TestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.client.login(username="borrower", password="Demo@12345")
        self.client.post(reverse("apply"), {
            "product": LoanProduct.objects.get(name="Personal").pk, "amount": "100000",
            "tenure": "12", "monthly_income": "60000", "existing_emi": "0",
            "collateral_value": "0",
            "document": SimpleUploadedFile("id.pdf", b"%PDF-1.4 demo")})
        self.app = LoanApplication.objects.get()

    def act(self, username, name, data=None):
        self.client.login(username=username, password="Demo@12345")
        return self.client.post(reverse("action", args=[self.app.pk, name]), data or {})

    def test_emi(self):
        self.assertEqual(calculate_emi(500000, 12, 36), Decimal("16607.15"))

    def test_full_cycle(self):
        self.act("officer", "assess", {"credit_score": 780, "employment_years": 8, "on_time_ratio": 0.98})
        self.act("risk", "decide", {"choice": "approve", "remarks": "Good profile"})
        self.act("finance", "disburse")
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "DISBURSED")
        self.assertEqual(self.app.instalments.count(), 12)
        total = sum(i.amount for i in self.app.instalments.all())
        self.act("borrower", "pay", {"amount": total, "reference_no": "R1"})
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "CLOSED")

    def test_borrower_cannot_approve(self):
        self.assertEqual(self.act("borrower", "decide", {"choice": "approve", "remarks": "x"}).status_code, 403)

    def test_cannot_disburse_unapproved(self):
        self.act("finance", "disburse")
        self.assertEqual(self.app.instalments.count(), 0)

    def test_other_borrower_cannot_view(self):
        User.objects.create_user("other", password="Demo@12345")
        self.client.login(username="other", password="Demo@12345")
        self.assertEqual(self.client.get(reverse("detail", args=[self.app.pk])).status_code, 404)

    def test_pages_render(self):
        for username in ["borrower", "officer"]:
            self.client.login(username=username, password="Demo@12345")
            self.assertEqual(self.client.get(reverse("home")).status_code, 200)
            self.assertEqual(self.client.get(reverse("detail", args=[self.app.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("overdue")).status_code, 200)
