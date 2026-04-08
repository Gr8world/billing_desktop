from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
    path("reports/daily/", views.daily_sales_report, name="daily_sales"),
    path("reports/monthly/", views.monthly_sales_report, name="monthly_sales"),
    path("reports/gst/", views.gst_report, name="gst_report"),
    path("reports/summary/", views.sales_summary, name="sales_summary"),
]
