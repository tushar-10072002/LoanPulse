from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("apply/", views.apply, name="apply"),
    path("applications/<int:pk>/", views.detail, name="detail"),
    path("applications/<int:pk>/<str:name>/", views.action, name="action"),
    path("reports/overdue/", views.overdue_report, name="overdue"),
]
