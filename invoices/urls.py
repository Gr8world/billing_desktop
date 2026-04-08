from django.urls import path
from . import views

app_name = "invoices"

urlpatterns = [
    path("", views.invoice_list, name="invoice_list"),
    path("create/", views.invoice_create, name="invoice_create"),
    path("update/<int:pk>/", views.invoice_update, name="invoice_update"),
    path("detail/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("delete/<int:pk>/", views.invoice_delete, name="invoice_delete"),
    path("print/<int:pk>/", views.invoice_print, name="invoice_print"),
    path("pdf/<int:pk>/", views.invoice_pdf, name="invoice_pdf"),
    # path("payment/<int:pk>/", views.invoice_payment, name="invoice_payment"),
    # path("payment-success/", views.invoice_payment_success, name="payment_success"),
    path("pay/<int:pk>/", views.record_payment, name="pay"),
    path("cancel/<int:pk>/", views.cancel_invoice, name="cancel_invoice"),
]
