from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.conf import settings
from .models import Invoice, InvoiceItem, InvoicePayment
from .forms import (
    InvoiceForm,
    InvoiceItemFormSet,
    InvoicePaymentForm,
    InvoiceSearchForm,
)
from companies.models import get_current_company
from customers.models import Customer
from products.models import Product
import os
import subprocess
import datetime
import json
from decimal import Decimal


def number_to_words(num):
    ones = [
        "",
        "One",
        "Two",
        "Three",
        "Four",
        "Five",
        "Six",
        "Seven",
        "Eight",
        "Nine",
        "Ten",
        "Eleven",
        "Twelve",
        "Thirteen",
        "Fourteen",
        "Fifteen",
        "Sixteen",
        "Seventeen",
        "Eighteen",
        "Nineteen",
    ]
    tens = [
        "",
        "",
        "Twenty",
        "Thirty",
        "Forty",
        "Fifty",
        "Sixty",
        "Seventy",
        "Eighty",
        "Ninety",
    ]

    if num == 0:
        return "Zero"

    if num < 20:
        return ones[num]
    if num < 100:
        return tens[num // 10] + ("" if num % 10 == 0 else " " + ones[num % 10])
    if num < 1000:
        return (
            ones[num // 100]
            + " Hundred"
            + ("" if num % 100 == 0 else " " + number_to_words(num % 100))
        )
    if num < 100000:
        return (
            number_to_words(num // 1000)
            + " Thousand"
            + ("" if num % 1000 == 0 else " " + number_to_words(num % 1000))
        )
    if num < 10000000:
        return (
            number_to_words(num // 100000)
            + " Lakh"
            + ("" if num % 100000 == 0 else " " + number_to_words(num % 100000))
        )
    return (
        number_to_words(num // 10000000)
        + " Crore"
        + ("" if num % 10000000 == 0 else " " + number_to_words(num % 10000000))
    )


def valid_item_forms(item_formset):
    for item_form in item_formset:
        cleaned_data = getattr(item_form, "cleaned_data", {})
        if cleaned_data.get("DELETE"):
            continue
        if cleaned_data.get("product") and cleaned_data.get("quantity"):
            yield item_form


def sync_invoice_payment_status(invoice):
    if invoice.pk:
        invoice.amount_paid = sum(
            (payment.amount for payment in invoice.payments.all()), Decimal("0")
        )
    else:
        invoice.amount_paid = Decimal(invoice.amount_paid or 0)
    invoice.amount_due = max(
        Decimal(invoice.grand_total or 0) - Decimal(invoice.amount_paid or 0),
        Decimal("0"),
    )

    if invoice.is_cancelled:
        invoice.payment_status = "cancelled"
    elif invoice.amount_due == 0 and invoice.grand_total:
        invoice.payment_status = "paid"
    elif invoice.amount_paid > 0:
        invoice.payment_status = "partial"
    else:
        invoice.payment_status = "unpaid"


def build_product_data(products):
    return [
        {
            "id": product.pk,
            "sale_price": str(product.sale_price),
            "gst_percentage": str(product.gst_percentage),
        }
        for product in products
    ]


def configure_invoice_form(form, item_formset, company, products):
    form.fields["customer"].queryset = Customer.objects.filter(company=company).order_by(
        "name"
    )
    for item_form in item_formset.forms:
        if "product" in item_form.fields:
            item_form.fields["product"].queryset = products


@login_required
def invoice_list(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    invoices = Invoice.objects.filter(company=company).select_related("customer")
    search_form = InvoiceSearchForm(request.GET)

    if search_form.is_valid():
        if search_form.cleaned_data["search"]:
            search = search_form.cleaned_data["search"]
            invoices = invoices.filter(
                Q(invoice_number__icontains=search)
                | Q(customer__name__icontains=search)
            )
        if search_form.cleaned_data["payment_status"]:
            invoices = invoices.filter(
                payment_status=search_form.cleaned_data["payment_status"]
            )
        if search_form.cleaned_data["from_date"]:
            invoices = invoices.filter(
                invoice_date__gte=search_form.cleaned_data["from_date"]
            )
        if search_form.cleaned_data["to_date"]:
            invoices = invoices.filter(
                invoice_date__lte=search_form.cleaned_data["to_date"]
            )

    paginator = Paginator(invoices, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    total_amount = invoices.aggregate(Sum("grand_total"))["grand_total__sum"] or 0
    unpaid_amount = (
        invoices.filter(payment_status="unpaid").aggregate(Sum("grand_total"))[
            "grand_total__sum"
        ]
        or 0
    )

    return render(
        request,
        "invoices/invoice_list.html",
        {
            "page_obj": page_obj,
            "search_form": search_form,
            "company": company,
            "total_amount": total_amount,
            "unpaid_amount": unpaid_amount,
        },
    )


@login_required
def invoice_create(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    products = Product.objects.filter(company=company, is_active=True)

    if request.method == "POST":
        form = InvoiceForm(request.POST, company=company)
        item_formset = InvoiceItemFormSet(request.POST, prefix="items")
        configure_invoice_form(form, item_formset, company, products)
        
        # Validate form and get count of valid items (those with product and quantity)
        form_valid = form.is_valid()
        try:
            item_formset_is_valid = item_formset.is_valid()
        except:
            item_formset_is_valid = False
            
        valid_items = list(valid_item_forms(item_formset))
        
        if form_valid and item_formset_is_valid and valid_items:
            invoice = form.save(commit=False)
            invoice.company = company
            invoice.created_by = request.user

            subtotal = Decimal("0")
            total_cgst = Decimal("0")
            total_sgst = Decimal("0")
            total_gst = Decimal("0")
            item_forms = list(valid_item_forms(item_formset))

            for item_form in item_forms:
                item = item_form.save(commit=False)
                item.product_name = item.product.name
                item.hsn_code = item.product.hsn_code or item.product.sac_code
                item.unit = item.product.unit
                item.calculate_amounts()
                subtotal += item.taxable_amount
                total_cgst += item.cgst_amount
                total_sgst += item.sgst_amount
                total_gst += item.cgst_amount + item.sgst_amount

            invoice.subtotal = subtotal
            invoice.total_cgst = total_cgst
            invoice.total_sgst = total_sgst
            invoice.total_gst = total_gst
            invoice.grand_total = subtotal + total_gst - Decimal(
                invoice.discount_amount or 0
            )
            sync_invoice_payment_status(invoice)

            if invoice.grand_total:
                invoice.amount_in_words = (
                    number_to_words(int(invoice.grand_total)) + " Rupees Only"
                )

            invoice.save()

            for item_form in item_forms:
                item = item_form.save(commit=False)
                item.invoice = invoice
                item.product_name = item.product.name
                item.hsn_code = item.product.hsn_code or item.product.sac_code
                item.unit = item.product.unit
                item.calculate_amounts()
                item.save()

                # Deduct stock using flexible unit system
                selling_unit = item.selling_unit or item.unit
                item.product.deduct_stock(item.quantity, selling_unit)

            # If earlier requests ended on an error page, old messages can remain
            # in the session and show up together. Clear queued messages so the
            # user sees only the latest success.
            for _ in messages.get_messages(request):
                pass
            messages.success(
                request, f"Invoice #{invoice.invoice_number} created successfully!"
            )
            return redirect("invoices:invoice_detail", pk=invoice.pk)
        else:
            # Validation failed - show error message
            if not form_valid or not item_formset_is_valid:
                if not valid_items:
                    messages.error(request, "Please add at least one invoice item.")
            return render(
                request,
                "invoices/invoice_form.html",
                {
                    "form": form,
                    "item_formset": item_formset,
                    "products": products,
                    "product_data_json": json.dumps(build_product_data(products)),
                    "action": "Create",
                },
            )
    else:
        form = InvoiceForm(company=company)
        item_formset = InvoiceItemFormSet(prefix="items")
        configure_invoice_form(form, item_formset, company, products)

    return render(
        request,
        "invoices/invoice_form.html",
        {
            "form": form,
            "item_formset": item_formset,
            "products": products,
            "product_data_json": json.dumps(build_product_data(products)),
            "action": "Create",
        },
    )


@login_required
def invoice_update(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    products = Product.objects.filter(company=company, is_active=True)

    if request.method == "POST":
        form = InvoiceForm(request.POST, instance=invoice, company=company)
        item_formset = InvoiceItemFormSet(
            request.POST, instance=invoice, prefix="items"
        )
        configure_invoice_form(form, item_formset, company, products)
        
        # Validate form and get count of valid items
        form_valid = form.is_valid()
        try:
            item_formset_is_valid = item_formset.is_valid()
        except:
            item_formset_is_valid = False
            
        valid_items = list(valid_item_forms(item_formset))
        
        if form_valid and item_formset_is_valid and valid_items:
            invoice = form.save(commit=False)

            subtotal = Decimal("0")
            total_cgst = Decimal("0")
            total_sgst = Decimal("0")
            total_gst = Decimal("0")

            for item in invoice.items.all():
                if item.product:
                    # Restore stock using the quantity in base unit
                    qty_in_base = item.quantity_in_base_unit or item.quantity
                    item.product.stock_quantity += Decimal(str(qty_in_base))
                    item.product.save(update_fields=["stock_quantity"])

            invoice.items.all().delete()

            item_forms = list(valid_item_forms(item_formset))
            for item_form in item_forms:
                item = item_form.save(commit=False)
                item.invoice = invoice
                item.product_name = item.product.name
                item.hsn_code = item.product.hsn_code or item.product.sac_code
                item.unit = item.product.unit
                item.calculate_amounts()
                subtotal += item.taxable_amount
                total_cgst += item.cgst_amount
                total_sgst += item.sgst_amount
                total_gst += item.cgst_amount + item.sgst_amount

            invoice.subtotal = subtotal
            invoice.total_cgst = total_cgst
            invoice.total_sgst = total_sgst
            invoice.total_gst = total_gst
            invoice.grand_total = subtotal + total_gst - Decimal(
                invoice.discount_amount or 0
            )
            invoice.amount_in_words = (
                number_to_words(int(invoice.grand_total)) + " Rupees Only"
            )
            sync_invoice_payment_status(invoice)
            invoice.save()

            for item_form in item_forms:
                item = item_form.save(commit=False)
                item.invoice = invoice
                item.product_name = item.product.name
                item.hsn_code = item.product.hsn_code or item.product.sac_code
                item.unit = item.product.unit
                item.calculate_amounts()
                item.save()

                # Deduct stock using flexible unit system
                selling_unit = item.selling_unit or item.unit
                item.product.deduct_stock(item.quantity, selling_unit)

            messages.success(
                request, f"Invoice #{invoice.invoice_number} updated successfully!"
            )
            return redirect("invoices:invoice_list")
        else:
            # Validation failed - show error message
            if not valid_items:
                messages.error(request, "Please add at least one invoice item.")
    else:
        form = InvoiceForm(instance=invoice, company=company)
        item_formset = InvoiceItemFormSet(instance=invoice, prefix="items")
        configure_invoice_form(form, item_formset, company, products)

    return render(
        request,
        "invoices/invoice_form.html",
        {
            "form": form,
            "item_formset": item_formset,
            "products": products,
            "product_data_json": json.dumps(build_product_data(products)),
            "invoice": invoice,
            "action": "Update",
        },
    )


@login_required
def invoice_detail(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    return render(
        request,
        "invoices/invoice_detail.html",
        {"invoice": invoice, "company": invoice.company},
    )


@login_required
def invoice_delete(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    if request.method == "POST":
        for item in invoice.items.all():
            if item.product:
                item.product.stock_quantity += item.quantity
                item.product.save(update_fields=["stock_quantity"])
        invoice.delete()
        messages.success(request, "Invoice deleted successfully!")
        return redirect("invoices:invoice_list")
    return render(request, "invoices/invoice_confirm_delete.html", {"invoice": invoice})


@login_required
def invoice_print(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    return render(
        request,
        "invoices/invoice_print.html",
        {"invoice": invoice, "company": invoice.company},
    )


@login_required
def invoice_pdf(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    invoice = get_object_or_404(Invoice, pk=pk, company=company)

    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer,
        Image,
    )
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from io import BytesIO
    from xml.sax.saxutils import escape as xml_escape

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )
    elements = []
    styles = getSampleStyleSheet()

    def register_pdf_font():
        font_name = "Helvetica"
        font_paths = [
            os.environ.get("PDF_FONT_PATH"),
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for font_path in font_paths:
            if not font_path:
                continue
            try:
                if os.path.exists(font_path):
                    pdfmetrics.registerFont(TTFont("AppFont", font_path))
                    return "AppFont", True
            except Exception:
                continue
        return font_name, False

    font_name, supports_unicode = register_pdf_font()
    currency = "₹" if supports_unicode else "Rs."

    def safe_text(value):
        text = "" if value is None else str(value)
        if supports_unicode:
            return text
        return text.encode("latin-1", "replace").decode("latin-1")

    def para_text(value):
        text = safe_text(value)
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        return xml_escape(text).replace("\n", "<br/>")

    base_style = ParagraphStyle(
        "Base",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=9,
        leading=11,
    )
    small_style = ParagraphStyle(
        "Small",
        parent=base_style,
        fontSize=8,
        leading=10,
        textColor=colors.grey,
    )
    title_style = ParagraphStyle(
        "CompanyTitle",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=14,
        leading=16,
        spaceAfter=2,
    )
    right_style = ParagraphStyle("Right", parent=base_style, alignment=TA_RIGHT)
    right_title_style = ParagraphStyle(
        "RightTitle",
        parent=base_style,
        alignment=TA_RIGHT,
        fontSize=14,
        leading=16,
        textColor=colors.HexColor("#0d6efd"),
        spaceAfter=2,
    )

    def P(text, style=base_style):
        return Paragraph(para_text(text), style)

    company_obj = invoice.company

    left = []
    if getattr(company_obj, "logo", None) and getattr(company_obj.logo, "path", None):
        try:
            if os.path.exists(company_obj.logo.path):
                img = Image(company_obj.logo.path)
                img.drawHeight = 18 * mm
                img.drawWidth = 18 * mm
                left.append(img)
                left.append(Spacer(1, 3))
        except Exception:
            pass

    left.extend(
        [
            P(company_obj.name, title_style),
            P(company_obj.address, base_style),
            P(
                f"{company_obj.city}, {company_obj.state} - {company_obj.pincode}",
                base_style,
            ),
        ]
    )
    if company_obj.gst_number:
        left.append(P(f"GSTIN: {company_obj.gst_number}", base_style))
    if company_obj.phone:
        left.append(P(f"Phone: {company_obj.phone}", base_style))
    if company_obj.email:
        left.append(P(f"Email: {company_obj.email}", base_style))

    status_text = "CANCELLED" if invoice.is_cancelled else safe_text(invoice.payment_status).upper()
    right = [
        P("INVOICE", right_title_style),
        P(f"#{invoice.invoice_number}", right_style),
        P(f"Date: {invoice.invoice_date}", right_style),
        P(f"Type: {invoice.get_invoice_type_display()}", right_style),
        P(f"Status: {status_text}", right_style),
    ]

    header_table = Table(
        [[left, right]],
        colWidths=[doc.width * 0.62, doc.width * 0.38],
        style=TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        ),
    )
    elements.append(header_table)
    elements.append(Spacer(1, 6))

    elements.append(P("Bill To:", ParagraphStyle("BillTo", parent=base_style, fontSize=10, leading=12)))
    elements.append(P(invoice.customer.name, ParagraphStyle("BillToName", parent=base_style, fontSize=11, leading=13)))
    if invoice.customer.address:
        elements.append(P(invoice.customer.address, base_style))
    city_state = ", ".join(
        part
        for part in [invoice.customer.city or "", invoice.customer.state or ""]
        if part
    )
    if city_state or invoice.customer.pincode:
        line = city_state
        if invoice.customer.pincode:
            line = f"{line} - {invoice.customer.pincode}" if line else invoice.customer.pincode
        elements.append(P(line, base_style))
    if invoice.customer.gst_number:
        elements.append(P(f"GSTIN: {invoice.customer.gst_number}", base_style))
    elements.append(Spacer(1, 10))

    def fmt_money(value):
        try:
            amount = Decimal(value or 0)
        except Exception:
            return "0.00"
        return f"{amount:.2f}"

    item_header_style = ParagraphStyle(
        "ItemHeader",
        parent=base_style,
        alignment=TA_LEFT,
        textColor=colors.white,
    )
    item_header_right_style = ParagraphStyle(
        "ItemHeaderRight",
        parent=item_header_style,
        alignment=TA_RIGHT,
    )

    item_rows = [
        [
            Paragraph("#", item_header_style),
            Paragraph("Description", item_header_style),
            Paragraph("HSN", item_header_style),
            Paragraph("Qty", item_header_style),
            Paragraph("Rate", item_header_right_style),
            Paragraph("Taxable", item_header_right_style),
            Paragraph("GST", item_header_right_style),
            Paragraph("Amount", item_header_right_style),
        ]
    ]

    for index, item in enumerate(invoice.items.all(), start=1):
        qty_text = f"{item.quantity} {item.unit}".strip()
        item_rows.append(
            [
                safe_text(index),
                P(item.product_name, base_style),
                safe_text(item.hsn_code or "-"),
                safe_text(qty_text),
                safe_text(f"{currency}{fmt_money(item.rate)}"),
                safe_text(f"{currency}{fmt_money(item.taxable_amount)}"),
                safe_text(f"{item.gst_percentage}%"),
                safe_text(f"{currency}{fmt_money(item.total_amount)}"),
            ]
        )

    col_fracs = [0.05, 0.35, 0.10, 0.10, 0.12, 0.12, 0.06, 0.10]
    col_widths = [doc.width * frac for frac in col_fracs]
    items_table = Table(item_rows, colWidths=col_widths, repeatRows=1)
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (2, 1), (3, -1), "CENTER"),
                ("ALIGN", (4, 1), (-1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(items_table)
    elements.append(Spacer(1, 10))

    totals = [
        ["Subtotal:", f"{currency}{fmt_money(invoice.subtotal)}"],
        ["CGST:", f"{currency}{fmt_money(invoice.total_cgst)}"],
        ["SGST:", f"{currency}{fmt_money(invoice.total_sgst)}"],
    ]
    if invoice.discount_amount and invoice.discount_amount > 0:
        totals.append(["Discount:", f"-{currency}{fmt_money(invoice.discount_amount)}"])
    totals.append(["Grand Total:", f"{currency}{fmt_money(invoice.grand_total)}"])

    totals_table = Table(
        totals,
        colWidths=[doc.width * 0.78, doc.width * 0.22],
    )
    totals_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("LINEABOVE", (0, -1), (-1, -1), 0.5, colors.grey),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f1f5ff")),
            ]
        )
    )
    elements.append(totals_table)

    if invoice.amount_in_words:
        elements.append(Spacer(1, 6))
        elements.append(P(invoice.amount_in_words, small_style))

    if invoice.notes:
        elements.append(Spacer(1, 8))
        elements.append(P(f"Notes: {invoice.notes}", base_style))

    if invoice.terms_conditions:
        elements.append(Spacer(1, 4))
        elements.append(P(f"Terms: {invoice.terms_conditions}", base_style))

    if company_obj.bank_name:
        elements.append(Spacer(1, 8))
        elements.append(P("Bank Details:", ParagraphStyle("BankTitle", parent=base_style, fontSize=10, leading=12)))
        elements.append(P(f"Bank: {company_obj.bank_name}", base_style))
        if company_obj.account_number:
            elements.append(P(f"A/C No: {company_obj.account_number}", base_style))
        if company_obj.ifsc_code:
            elements.append(P(f"IFSC: {company_obj.ifsc_code}", base_style))
        if company_obj.upi_id:
            elements.append(P(f"UPI: {company_obj.upi_id}", base_style))

    elements.append(Spacer(1, 10))
    elements.append(P("Thank you for your business!", small_style))

    doc.build(elements)
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="Invoice_{invoice.invoice_number}.pdf"'
    )
    return response


@login_required
def record_payment(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    if request.method == "POST":
        form = InvoicePaymentForm(request.POST, invoice=invoice)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.invoice = invoice
            payment.save()

            sync_invoice_payment_status(invoice)
            invoice.save()

            messages.success(request, f"Payment of Rs. {payment.amount} recorded successfully!")
            return redirect("invoices:invoice_detail", pk=invoice.pk)
    else:
        form = InvoicePaymentForm(
            initial={"payment_date": datetime.date.today()}, invoice=invoice
        )
    return render(
        request, "invoices/record_payment.html", {"form": form, "invoice": invoice}
    )


# @login_required
# def invoice_payment(request, pk):
#     """Display dedicated payment page with Razorpay QR code for customer to scan and pay."""
#     company = get_current_company(request)
#     if not company:
#         messages.warning(request, "Create or select a company first.")
#         return redirect("companies:company_list")

#     invoice = get_object_or_404(Invoice, pk=pk, company=company)
    
#     # Create Razorpay Order
#     import razorpay
#     razorpay_client = razorpay.Client(
#         auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
#     )
    
#     try:
#         # Convert amount to paise (Razorpay uses smallest currency unit)
#         amount_paise = int(invoice.grand_total * 100)
        
#         order_data = {
#             "amount": amount_paise,
#             "currency": "INR",
#             "receipt": f"Invoice_{invoice.invoice_number}",
#             "notes": {
#                 "invoice_id": str(invoice.id),
#                 "customer": invoice.customer.name,
#                 "company": company.name,
#             }
#         }
        
#         razorpay_order = razorpay_client.order.create(data=order_data)
#         order_id = razorpay_order["id"]
        
#         # Generate QR code from Razorpay order
#         import qrcode
#         from io import BytesIO
#         import base64
        
#         # Use Razorpay short URL for QR code (format: https://rzp.io/{short_code})
#         # We'll create a payment link QR instead
#         qr_text = f"upi://pay?tn=Invoice%20{invoice.invoice_number}&am={invoice.grand_total}&tr=INV{invoice.pk}"
        
#         # Generate QR code
#         qr = qrcode.QRCode(version=1, box_size=10, border=4)
#         qr.add_data(qr_text)
#         qr.make(fit=True)
        
#         img = qr.make_image(fill_color="black", back_color="white")
#         buf = BytesIO()
#         img.save(buf, format='PNG')
#         buf.seek(0)
#         img_base64 = base64.b64encode(buf.getvalue()).decode()
        
#         context = {
#             "invoice": invoice,
#             "company": company,
#             "razorpay_key_id": settings.RAZORPAY_KEY_ID,
#             "razorpay_order_id": order_id,
#             "razorpay_amount": amount_paise,
#             "payment_qr": img_base64,
#         }
#     except Exception as e:
#         messages.error(request, f"Error creating payment order: {str(e)}")
#         context = {
#             "invoice": invoice,
#             "company": company,
#             "error": str(e),
#         }
    
#     return render(request, "invoices/invoice_payment.html", context)


# @login_required
# def invoice_payment_success(request):
#     """Handle successful Razorpay payment for invoice"""
#     import hmac
#     import hashlib
    
#     if request.method == 'POST':
#         try:
#             import json
#             data = json.loads(request.body)
            
#             razorpay_payment_id = data.get('razorpay_payment_id')
#             razorpay_order_id = data.get('razorpay_order_id')
#             razorpay_signature = data.get('razorpay_signature')
#             invoice_id = data.get('invoice_id')
            
#             # Verify signature
#             signature_data = f"{razorpay_order_id}|{razorpay_payment_id}"
#             signature = hmac.new(
#                 settings.RAZORPAY_KEY_SECRET.encode(),
#                 signature_data.encode(),
#                 hashlib.sha256
#             ).hexdigest()
            
#             if signature != razorpay_signature:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': 'Payment verification failed!'
#                 }, status=400)
            
#             # Get invoice
#             invoice = get_object_or_404(Invoice, pk=invoice_id)
#             company = get_current_company(request)
            
#             if invoice.company != company:
#                 return JsonResponse({
#                     'status': 'error',
#                     'message': 'Unauthorized access to invoice!'
#                 }, status=403)
            
#             # Record payment
#             payment = InvoicePayment.objects.create(
#                 invoice=invoice,
#                 amount=invoice.grand_total,
#                 payment_date=datetime.date.today(),
#                 payment_method='razorpay',
#             )
            
#             # Update invoice payment status
#             sync_invoice_payment_status(invoice)
#             invoice.save()
            
#             return JsonResponse({
#                 'status': 'success',
#                 'message': 'Payment recorded successfully!'
#             })
            
#         except Exception as e:
#             return JsonResponse({
#                 'status': 'error',
#                 'message': str(e)
#             }, status=500)
    
#     return JsonResponse({
#         'status': 'error',
#         'message': 'Invalid request method'
#     }, status=405)


@login_required
def cancel_invoice(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    invoice = get_object_or_404(Invoice, pk=pk, company=company)
    if request.method == "POST":
        reason = request.POST.get("reason", "")
        if not invoice.is_cancelled:
            for item in invoice.items.all():
                if item.product:
                    item.product.stock_quantity += item.quantity
                    item.product.save(update_fields=["stock_quantity"])
        invoice.is_cancelled = True
        invoice.cancelled_reason = reason
        sync_invoice_payment_status(invoice)
        invoice.save()
        messages.success(
            request, f"Invoice #{invoice.invoice_number} has been cancelled."
        )
        return redirect("invoices:invoice_list")
    return render(request, "invoices/cancel_invoice.html", {"invoice": invoice})
