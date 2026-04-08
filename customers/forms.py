from django import forms
from billing_desktop.validators import (
    normalize_multiline_text,
    normalize_text,
    validate_email,
    validate_gst_number,
    validate_phone,
    validate_pincode,
)
from .models import Customer


class CustomerForm(forms.ModelForm):
    def __init__(self, *args, company=None, **kwargs):
        self.company = company
        super().__init__(*args, **kwargs)

    class Meta:
        model = Customer
        fields = [
            "name",
            "phone",
            "email",
            "address",
            "city",
            "state",
            "pincode",
            "gst_number",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Customer Name"}
            ),
            "phone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Phone Number"}
            ),
            "email": forms.EmailInput(
                attrs={"class": "form-control", "placeholder": "Email Address"}
            ),
            "address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Full Address",
                }
            ),
            "city": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "City"}
            ),
            "state": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "State"}
            ),
            "pincode": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Pincode"}
            ),
            "gst_number": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "GST Number"}
            ),
        }

    def clean_name(self):
        name = normalize_text(self.cleaned_data["name"])
        if not name:
            raise forms.ValidationError("Customer name cannot be empty.")
        if len(name) < 2:
            raise forms.ValidationError(
                "Customer name must be at least 2 characters long."
            )
        return name

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "")
        if phone:
            return validate_phone(phone)
        return phone

    def clean_email(self):
        email = validate_email(self.cleaned_data.get("email", ""))
        if email and self.company:
            if (
                Customer.objects.filter(company=self.company, email=email)
                .exclude(pk=self.instance.pk)
                .exists()
            ):
                raise forms.ValidationError(
                    "This email is already registered for another customer in this company."
                )
        return email

    def clean_address(self):
        address = normalize_multiline_text(self.cleaned_data.get("address", ""))
        if address and len(address) < 5:
            raise forms.ValidationError("Address must be at least 5 characters long.")
        return address

    def clean_city(self):
        city = normalize_text(self.cleaned_data.get("city", ""))
        if city and len(city) < 2:
            raise forms.ValidationError("City name must be at least 2 characters long.")
        return city

    def clean_state(self):
        state = normalize_text(self.cleaned_data.get("state", ""))
        if state and len(state) < 2:
            raise forms.ValidationError(
                "State name must be at least 2 characters long."
            )
        return state

    def clean_pincode(self):
        value = self.cleaned_data.get("pincode", "")
        return validate_pincode(value) if value else ""

    def clean_gst_number(self):
        return validate_gst_number(self.cleaned_data.get("gst_number", ""))

    def clean(self):
        cleaned_data = super().clean()
        gst_number = cleaned_data.get("gst_number")
        if (
            self.company
            and gst_number
            and Customer.objects.filter(company=self.company, gst_number=gst_number)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            self.add_error(
                "gst_number",
                "This GST number is already assigned to another customer in this company.",
            )
        return cleaned_data


class CustomerSearchForm(forms.Form):
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Search by name, phone, email or GST",
            }
        ),
    )
