from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.http import HttpResponseRedirect
from .models import Company
from .forms import CompanyForm


@login_required
def company_list(request):
    companies = Company.objects.filter(user=request.user)
    return render(request, "companies/company_list.html", {"companies": companies})


@login_required
def company_create(request):
    if request.method == "POST":
        form = CompanyForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            company = form.save(commit=False)
            company.user = request.user
            company.save()
            request.session["company_id"] = company.id
            messages.success(request, f'Company "{company.name}" created successfully!')
            return redirect("dashboard:home")
    else:
        form = CompanyForm(user=request.user)
    return render(
        request, "companies/company_form.html", {"form": form, "action": "Create"}
    )


@login_required
def company_update(request, pk):
    company = get_object_or_404(Company, pk=pk, user=request.user)
    if request.method == "POST":
        form = CompanyForm(
            request.POST, request.FILES, instance=company, user=request.user
        )
        if form.is_valid():
            form.save()
            messages.success(request, f'Company "{company.name}" updated successfully!')
            return redirect("companies:company_list")
    else:
        form = CompanyForm(instance=company, user=request.user)
    return render(
        request,
        "companies/company_form.html",
        {"form": form, "action": "Update", "company": company},
    )


@login_required
def company_delete(request, pk):
    company = get_object_or_404(Company, pk=pk, user=request.user)
    if request.method == "POST":
        company.delete()
        messages.success(request, "Company deleted successfully!")
        if request.session.get("company_id") == company.id:
            del request.session["company_id"]
        return redirect("companies:company_list")
    return render(
        request, "companies/company_confirm_delete.html", {"company": company}
    )


@login_required
def switch_company(request, pk):
    company = get_object_or_404(Company, pk=pk, user=request.user)
    request.session["company_id"] = company.id
    messages.success(request, f"Switched to company: {company.name}")
    return HttpResponseRedirect(request.META.get("HTTP_REFERER", "/dashboard/"))
