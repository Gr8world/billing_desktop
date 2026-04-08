import re

from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator


PHONE_REGEX = re.compile(r"^\d{10}$")
PINCODE_REGEX = re.compile(r"^\d{6}$")
GST_REGEX = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}Z[A-Z\d]{1}$")
PAN_REGEX = re.compile(r"^[A-Z]{5}\d{4}[A-Z]{1}$")
IFSC_REGEX = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")
ACCOUNT_NUMBER_REGEX = re.compile(r"^\d{6,18}$")
UPI_ID_REGEX = re.compile(r"^[a-zA-Z0-9.\-_]{3,256}@[a-zA-Z]{2,64}$")
HSN_CODE_REGEX = re.compile(r"^\d{4,8}$")
SAC_CODE_REGEX = re.compile(r"^\d{4,6}$")
NAME_REGEX = re.compile(r"^[a-zA-Z\s\.\'\-]+$")

email_validator = EmailValidator()


def normalize_text(value):
    return " ".join((value or "").strip().split())


def normalize_multiline_text(value):
    lines = [line.strip() for line in (value or "").strip().splitlines()]
    return "\n".join(line for line in lines if line)


def normalize_upper(value):
    return normalize_text(value).upper()


def validate_phone(value):
    normalized = re.sub(r"\D", "", value or "")
    # Allow common India formats like +91XXXXXXXXXX or 0XXXXXXXXXX
    if len(normalized) == 12 and normalized.startswith("91"):
        normalized = normalized[2:]
    if len(normalized) == 11 and normalized.startswith("0"):
        normalized = normalized[1:]
    if not PHONE_REGEX.match(normalized):
        raise ValidationError("Enter a valid 10-digit phone number.")
    return normalized


def validate_pincode(value):
    normalized = re.sub(r"\D", "", value or "")
    if not PINCODE_REGEX.match(normalized):
        raise ValidationError("Enter a valid 6-digit pincode.")
    return normalized


def validate_gst_number(value):
    normalized = normalize_upper(value)
    if normalized and not GST_REGEX.match(normalized):
        raise ValidationError("Enter a valid GST number.")
    return normalized


def validate_pan_number(value):
    normalized = normalize_upper(value)
    if normalized and not PAN_REGEX.match(normalized):
        raise ValidationError("Enter a valid PAN number.")
    return normalized


def validate_ifsc_code(value):
    normalized = normalize_upper(value)
    if normalized and not IFSC_REGEX.match(normalized):
        raise ValidationError("Enter a valid IFSC code.")
    return normalized


def validate_account_number(value):
    normalized = re.sub(r"\s+", "", value or "")
    if normalized and not ACCOUNT_NUMBER_REGEX.match(normalized):
        raise ValidationError("Enter a valid account number.")
    return normalized


def validate_upi_id(value):
    normalized = (value or "").strip().lower()
    if normalized and not UPI_ID_REGEX.match(normalized):
        raise ValidationError("Enter a valid UPI ID (e.g., name@upi, name@bank).")
    return normalized


def validate_hsn_code(value):
    normalized = re.sub(r"\s+", "", value or "")
    if normalized and not HSN_CODE_REGEX.match(normalized):
        raise ValidationError("Enter a valid HSN code (4 to 8 digits).")
    return normalized


def validate_sac_code(value):
    normalized = re.sub(r"\s+", "", value or "")
    if normalized and not SAC_CODE_REGEX.match(normalized):
        raise ValidationError("Enter a valid SAC code (4 to 6 digits).")
    return normalized


def validate_email(value):
    normalized = (value or "").strip().lower()
    if normalized:
        try:
            email_validator(normalized)
        except ValidationError:
            raise ValidationError("Enter a valid email address.")
    return normalized


def validate_name(value):
    normalized = normalize_text(value)
    if normalized and not NAME_REGEX.match(normalized):
        raise ValidationError(
            "Name can only contain letters, spaces, hyphens, and apostrophes."
        )
    return normalized
