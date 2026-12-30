from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from loans.models import Instalment, Notification
from loans.workflow import notify


class Command(BaseCommand):
    help = "Send due (next 3 days) and overdue reminders, once per instalment per day."

    def handle(self, *args, **options):
        today = timezone.localdate()
        sent = 0
        for item in Instalment.objects.filter(due_date__lte=today + timedelta(days=3)):
            if item.due <= 0:
                continue
            word = "overdue" if item.due_date < today else "due"
            user = item.application.borrower
            text = (f"Application #{item.application_id}: instalment {item.seq} of Rs. {item.due} "
                    f"{word} ({item.due_date})")
            if not Notification.objects.filter(user=user, message=text, created_at__date=today).exists():
                notify(user, text)
                sent += 1
        self.stdout.write(f"{sent} reminder(s) sent.")
