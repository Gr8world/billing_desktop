from django import forms
from billing_desktop.validators import (
    normalize_multiline_text,
    normalize_text,
    validate_account_number,
    validate_email,
    validate_gst_number,
    validate_ifsc_code,
    validate_name,
    validate_pan_number,
    validate_phone,
    validate_pincode,
    validate_upi_id,
)
from .models import Company


class CompanyForm(forms.ModelForm):
    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    class Meta:
        model = Company
        fields = [
            "name",
            "owner_name",
            "phone",
            "email",
            "address",
            "city",
            "state",
            "pincode",
            "gst_number",
            "pan_number",
            "logo",
            "bank_name",
            "account_number",
            "ifsc_code",
            "upi_id",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "owner_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "city": forms.TextInput(attrs={"class": "form-control"}),
            "state": forms.TextInput(attrs={"class": "form-control"}),
            "pincode": forms.TextInput(attrs={"class": "form-control"}),
            "gst_number": forms.TextInput(attrs={"class": "form-control"}),
            "pan_number": forms.TextInput(attrs={"class": "form-control"}),
            "logo": forms.FileInput(attrs={"class": "form-control"}),
            "bank_name": forms.TextInput(attrs={"class": "form-control"}),
            "account_number": forms.TextInput(attrs={"class": "form-control"}),
            "ifsc_code": forms.TextInput(attrs={"class": "form-control"}),
            "upi_id": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "name@bank"}
            ),
        }

    def clean_name(self):
        name = normalize_text(self.cleaned_data["name"])
        if not name:
            raise forms.ValidationError("Company name cannot be empty.")
        if len(name) < 2:
            raise forms.ValidationError(
                "Company name must be at least 2 characters long."
            )
        if (
            self.user
            and Company.objects.filter(user=self.user, name__iexact=name)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("You already have a company with this name.")
        return name

    def clean_owner_name(self):
        owner = validate_name(self.cleaned_data["owner_name"])
        if not owner:
            raise forms.ValidationError("Owner name cannot be empty.")
        if len(owner) < 2:
            raise forms.ValidationError(
                "Owner name must be at least 2 characters long."
            )
        return owner

    def clean_phone(self):
        return validate_phone(self.cleaned_data["phone"])

    def clean_address(self):
        return normalize_multiline_text(self.cleaned_data["address"])

    def clean_city(self):
        return normalize_text(self.cleaned_data["city"])

    def clean_state(self):
        return normalize_text(self.cleaned_data["state"])

    def clean_pincode(self):
        return validate_pincode(self.cleaned_data["pincode"])

    def clean_email(self):
        return validate_email(self.cleaned_data.get("email", ""))

    def clean_gst_number(self):
        return validate_gst_number(self.cleaned_data.get("gst_number", ""))

    def clean_pan_number(self):
        return validate_pan_number(self.cleaned_data.get("pan_number", ""))

    def clean_bank_name(self):
        return normalize_text(self.cleaned_data.get("bank_name", ""))

    def clean_account_number(self):
        return validate_account_number(self.cleaned_data.get("account_number", ""))

    def clean_ifsc_code(self):
        return validate_ifsc_code(self.cleaned_data.get("ifsc_code", ""))

    def clean_upi_id(self):
        return validate_upi_id(self.cleaned_data.get("upi_id", ""))

    def clean(self):
        cleaned_data = super().clean()
        account_number = cleaned_data.get("account_number")
        bank_name = cleaned_data.get("bank_name")

        if account_number and not bank_name:
            self.add_error(
                "bank_name", "Bank name is required when account number is provided."
            )

        if bank_name and not account_number:
            self.add_error(
                "account_number",
                "Account number is required when bank name is provided.",
            )

        return cleaned_data
