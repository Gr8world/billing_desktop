from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.sessions.middleware import SessionMiddleware
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse

from accounts.models import User
from companies.forms import CompanyForm
from companies.models import Company
from customers.models import Customer
from customers.views import customer_list
from invoices.forms import InvoicePaymentForm
from invoices.models import Invoice
from products.models import Category, Product
from products.views import product_create


def build_company(user, name):
    return Company.objects.create(
        user=user,
        name=name,
        owner_name="Owner Name",
        phone="9876543210",
        email=f"{name.lower().replace(' ', '')}@example.com",
        address="Main market",
        city="Delhi",
        state="Delhi",
        pincode="110001",
    )


class CompanyIsolationTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(username="owner", password="pass12345")
        self.other_user = User.objects.create_user(
            username="otherowner", password="pass12345"
        )
        self.company_one = build_company(self.user, "Alpha Traders")
        self.company_two = build_company(self.user, "Beta Traders")
        self.other_company = build_company(self.other_user, "Gamma Traders")

    def prepare_request(self, request, company_id):
        request.user = self.user
        middleware = SessionMiddleware(lambda req: None)
        middleware.process_request(request)
        request.session["company_id"] = company_id
        request.session.save()
        return request

    @staticmethod
    def capture_render(request, template_name, context):
        request.captured_template = template_name
        request.captured_context = context
        return HttpResponse("ok")

    def test_customer_list_uses_selected_company(self):
        Customer.objects.create(
            company=self.company_one,
            name="Alpha Customer",
            phone="9999999999",
        )
        Customer.objects.create(
            company=self.company_two,
            name="Beta Customer",
            phone="8888888888",
        )

        request = self.prepare_request(
            self.factory.get(reverse("customers:customer_list")), self.company_two.id
        )
        with patch("customers.views.render", side_effect=self.capture_render):
            response = customer_list(request)

        self.assertEqual(response.status_code, 200)
        page_items = list(request.captured_context["page_obj"].object_list)
        self.assertEqual([customer.name for customer in page_items], ["Beta Customer"])

    def test_cross_company_category_injection_is_rejected(self):
        foreign_category = Category.objects.create(
            company=self.other_company,
            name="Foreign Category",
        )

        request = self.prepare_request(
            self.factory.post(
                reverse("products:product_create"),
                data={
                    "name": "Ceiling Fan",
                    "category": foreign_category.id,
                    "hsn_code": "84145110",
                    "sac_code": "",
                    "unit": "pcs",
                    "purchase_price": "1000.00",
                    "sale_price": "1200.00",
                    "gst_percentage": "18.00",
                    "stock_quantity": "10.00",
                    "min_stock_level": "2.00",
                    "description": "New stock",
                    "is_active": "on",
                },
            ),
            self.company_one.id,
        )
        with patch("products.views.render", side_effect=self.capture_render):
            response = product_create(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Product.objects.count(), 0)
        self.assertTrue(request.captured_context["form"].errors.get("category"))


class ValidationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="validator", password="pass12345")
        self.company = build_company(self.user, "Valid Co")
        self.customer = Customer.objects.create(
            company=self.company,
            name="Valid Customer",
            phone="9999999999",
        )

    def test_company_form_rejects_invalid_identifiers(self):
        form = CompanyForm(
            user=self.user,
            data={
                "name": "Second Co",
                "owner_name": "Owner",
                "phone": "123",
                "email": "owner@example.com",
                "address": "Street 1",
                "city": "Delhi",
                "state": "Delhi",
                "pincode": "12",
                "gst_number": "BADGST",
                "pan_number": "BADPAN",
                "bank_name": "Test Bank",
                "account_number": "12AB",
                "ifsc_code": "BADCODE",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)
        self.assertIn("pincode", form.errors)
        self.assertIn("gst_number", form.errors)
        self.assertIn("pan_number", form.errors)
        self.assertIn("account_number", form.errors)
        self.assertIn("ifsc_code", form.errors)

    def test_payment_amount_cannot_exceed_due(self):
        invoice = Invoice.objects.create(
            company=self.company,
            customer=self.customer,
            invoice_number="VAL/00001",
            invoice_date=date(2026, 4, 3),
            subtotal=Decimal("100.00"),
            total_cgst=Decimal("0.00"),
            total_sgst=Decimal("0.00"),
            total_gst=Decimal("0.00"),
            grand_total=Decimal("100.00"),
            amount_paid=Decimal("60.00"),
            amount_due=Decimal("40.00"),
            created_by=self.user,
        )

        form = InvoicePaymentForm(
            invoice=invoice,
            data={
                "amount": "50.00",
                "payment_method": "cash",
                "payment_date": "2026-04-03",
                "transaction_id": "TXN-1",
                "notes": "Extra payment",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertIn("amount", form.errors)


class OnboardingFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="onboarding", password="pass12345")

    def test_customer_list_redirects_to_company_list_when_no_company(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("customers:customer_list"))

        self.assertRedirects(response, reverse("companies:company_list"))

    def test_company_create_shows_validation_errors(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("companies:company_create"),
            data={
                "name": "New Co",
                "owner_name": "Owner",
                "phone": "123",
                "email": "owner@example.com",
                "address": "Street 1",
                "city": "Delhi",
                "state": "Delhi",
                "pincode": "12",
                "gst_number": "",
                "pan_number": "",
                "bank_name": "",
                "account_number": "",
                "ifsc_code": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a valid 10-digit phone number.")
        self.assertContains(response, "Enter a valid 6-digit pincode.")
