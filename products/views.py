from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import F, Q
from .models import Product, Category
from .forms import ProductForm, ProductSearchForm
from companies.models import get_current_company


@login_required
def product_list(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    products = Product.objects.filter(company=company, is_active=True).select_related(
        "category"
    )
    categories = Category.objects.filter(company=company)

    search_form = ProductSearchForm(request.GET)
    search_form.fields["category"].queryset = categories

    if search_form.is_valid():
        if search_form.cleaned_data["search"]:
            search = search_form.cleaned_data["search"]
            products = products.filter(
                Q(name__icontains=search)
                | Q(hsn_code__icontains=search)
                | Q(sac_code__icontains=search)
            )
        if search_form.cleaned_data["category"]:
            products = products.filter(category=search_form.cleaned_data["category"])

    low_stock_count = products.filter(stock_quantity__lte=F("min_stock_level")).count()

    paginator = Paginator(products, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "products/product_list.html",
        {
            "page_obj": page_obj,
            "search_form": search_form,
            "company": company,
            "low_stock_count": low_stock_count,
            "categories": categories,
        },
    )


@login_required
def product_create(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    if request.method == "POST":
        form = ProductForm(request.POST, company=company)
        if form.is_valid():
            product = form.save(commit=False)
            product.company = company
            product.save()
            messages.success(request, f'Product "{product.name}" created successfully!')
            return redirect("products:product_list")
    else:
        form = ProductForm(company=company)
    return render(
        request, "products/product_form.html", {"form": form, "action": "Create"}
    )


@login_required
def product_update(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    product = get_object_or_404(Product, pk=pk, company=company)

    if request.method == "POST":
        form = ProductForm(request.POST, instance=product, company=company)
        if form.is_valid():
            form.save()
            messages.success(request, f'Product "{product.name}" updated successfully!')
            return redirect("products:product_list")
    else:
        form = ProductForm(instance=product, company=company)
    return render(
        request,
        "products/product_form.html",
        {"form": form, "action": "Update", "product": product},
    )


@login_required
def product_delete(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    product = get_object_or_404(Product, pk=pk, company=company)
    if request.method == "POST":
        product.delete()
        messages.success(request, "Product deleted successfully!")
        return redirect("products:product_list")
    return render(request, "products/product_confirm_delete.html", {"product": product})


@login_required
def product_detail(request, pk):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    product = get_object_or_404(Product, pk=pk, company=company)
    return render(request, "products/product_detail.html", {"product": product})


@login_required
def low_stock_list(request):
    company = get_current_company(request)
    if not company:
        messages.warning(request, "Create or select a company first.")
        return redirect("companies:company_list")

    products = Product.objects.filter(
        company=company, is_active=True, stock_quantity__lte=F("min_stock_level")
    ).select_related("category")
    paginator = Paginator(products, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    return render(
        request,
        "products/low_stock_list.html",
        {"page_obj": page_obj, "company": company},
    )
