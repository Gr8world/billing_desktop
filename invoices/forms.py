from django import forms
from django.forms import inlineformset_factory
from billing_desktop.validators import normalize_multiline_text, normalize_text
from .models import Invoice, InvoiceItem, InvoicePayment


class InvoiceForm(forms.ModelForm):
    def __init__(self, *args, company=None, **kwargs):
        self.company = company
        super().__init__(*args, **kwargs)
        if company:
            self.fields["customer"].queryset = company.customers.order_by("name")
        else:
            self.fields["customer"].queryset = self.fields["customer"].queryset.none()

    class Meta:
        model = Invoice
        fields = [
            "customer",
            "invoice_type",
            "invoice_date",
            "payment_status",
            "payment_method",
            "discount_amount",
            "notes",
            "terms_conditions",
        ]
        widgets = {
            "customer": forms.Select(attrs={"class": "form-select"}),
            "invoice_type": forms.Select(attrs={"class": "form-select"}),
            "invoice_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "payment_status": forms.Select(attrs={"class": "form-select"}),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
            "discount_amount": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "terms_conditions": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }

    def clean_discount_amount(self):
        value = self.cleaned_data["discount_amount"]
        if value < 0:
            raise forms.ValidationError("Discount amount cannot be negative.")
        return value

    def clean_invoice_date(self):
        from datetime import date

        invoice_date = self.cleaned_data.get("invoice_date")
        if invoice_date and invoice_date > date.today():
            raise forms.ValidationError("Invoice date cannot be in the future.")
        return invoice_date

    def clean_notes(self):
        return normalize_multiline_text(self.cleaned_data.get("notes", ""))

    def clean_terms_conditions(self):
        return normalize_multiline_text(self.cleaned_data.get("terms_conditions", ""))

    def clean(self):
        cleaned_data = super().clean()
        customer = cleaned_data.get("customer")
        invoice_date = cleaned_data.get("invoice_date")

        if not customer:
            self.add_error("customer", "Please select a customer.")

        if not invoice_date:
            self.add_error("invoice_date", "Please select an invoice date.")

        return cleaned_data


class InvoiceItemForm(forms.ModelForm):
    selling_unit_options = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control selling-unit-select",
                "placeholder": "Optional: Select a preset unit or type custom",
                "data-product-conversions": "{}",
            }
        ),
        label="Selling Unit",
        help_text="Choose a unit from product's preset units or leave for base unit",
    )

    class Meta:
        model = InvoiceItem
        fields = [
            "product",
            "quantity",
            "rate",
            "gst_percentage",
            "discount_percentage",
        ]
        widgets = {
            "product": forms.Select(attrs={"class": "form-select product-select"}),
            "quantity": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0.01"}
            ),
            "rate": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "gst_percentage": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "discount_percentage": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
        }

    def clean_quantity(self):
        value = self.cleaned_data["quantity"]
        product = self.cleaned_data.get("product")

        if value <= 0:
            raise forms.ValidationError("Quantity must be greater than zero.")

        if product:
            if not product.can_sell_qty(value):
                raise forms.ValidationError(
                    f"Quantity {value} exceeds available stock {product.stock_quantity} {product.unit}."
                )
            if product.is_expired():
                raise forms.ValidationError("Product is expired and cannot be sold.")

        return value

    def clean_rate(self):
        value = self.cleaned_data["rate"]
        if value < 0:
            raise forms.ValidationError("Rate cannot be negative.")
        if value == 0:
            raise forms.ValidationError("Rate must be greater than zero.")
        return value

    def clean_gst_percentage(self):
        value = self.cleaned_data["gst_percentage"]
        if value < 0 or value > 100:
            raise forms.ValidationError("GST percentage must be between 0 and 100.")
        return value

    def clean_discount_percentage(self):
        value = self.cleaned_data["discount_percentage"]
        if value < 0 or value > 100:
            raise forms.ValidationError(
                "Discount percentage must be between 0 and 100."
            )
        return value

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get("product")
        quantity = cleaned_data.get("quantity")
        rate = cleaned_data.get("rate")

        # Check if product is selected
        if not product and (quantity or rate):
            self.add_error("product", "Please select a product.")

        # Check if quantity and rate are provided
        if product and not quantity:
            self.add_error("quantity", "Quantity is required.")

        if product and not rate:
            self.add_error("rate", "Rate is required.")

        return cleaned_data


class InvoicePaymentForm(forms.ModelForm):
    def __init__(self, *args, invoice=None, **kwargs):
        self.invoice = invoice
        super().__init__(*args, **kwargs)

    class Meta:
        model = InvoicePayment
        fields = ["amount", "payment_method", "payment_date", "transaction_id", "notes"]
        widgets = {
            "amount": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
            "payment_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "transaction_id": forms.TextInput(attrs={"class": "form-control"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0:
            raise forms.ValidationError("Payment amount must be greater than zero.")
        if self.invoice and amount > self.invoice.amount_due:
            raise forms.ValidationError("Payment amount cannot exceed the pending due.")
        return amount

    def clean_transaction_id(self):
        return normalize_text(self.cleaned_data.get("transaction_id", ""))

    def clean_notes(self):
        return normalize_multiline_text(self.cleaned_data.get("notes", ""))


class InvoiceSearchForm(forms.Form):
    STATUS_CHOICES = [("", "All Status")] + list(Invoice.PAYMENT_STATUS)
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Invoice #, Customer name"}
        ),
    )
    payment_status = forms.ChoiceField(
        required=False,
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    from_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    to_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )

    def clean(self):
        cleaned_data = super().clean()
        from_date = cleaned_data.get("from_date")
        to_date = cleaned_data.get("to_date")
        if from_date and to_date and from_date > to_date:
            raise forms.ValidationError("From date cannot be later than To date.")
        return cleaned_data


InvoiceItemFormSet = inlineformset_factory(
    Invoice,
    InvoiceItem,
    form=InvoiceItemForm,
    fields=["product", "quantity", "rate", "gst_percentage", "discount_percentage"],
    extra=1,
    can_delete=True,
)
