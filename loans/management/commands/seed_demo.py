from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from loans.models import LoanProduct


class Command(BaseCommand):
    help = "Create demo products and users (for local demonstration only)."

    def handle(self, *args, **options):
        for name, rate, low, high, months in [
                ("Personal", 14, 50000, 800000, 48), ("Home", 9, 1000000, 6000000, 240),
                ("Vehicle", 10.5, 200000, 1500000, 60), ("Education", 11, 100000, 2000000, 120)]:
            LoanProduct.objects.get_or_create(name=name, defaults={
                "annual_rate": rate, "min_amount": low, "max_amount": high, "max_tenure": months})
        for username, role in [("borrower", None), ("officer", "officer"),
                               ("risk", "risk"), ("finance", "finance")]:
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password("Demo@12345")
                user.save()
            if role:
                user.groups.add(Group.objects.get_or_create(name=role)[0])
        self.stdout.write("Demo data ready. Password for all demo users: Demo@12345")
