from django.contrib import admin

from .models import AuditLog, LoanApplication, LoanProduct, Notification, Payment

admin.site.register([LoanProduct, LoanApplication, Payment, Notification, AuditLog])
