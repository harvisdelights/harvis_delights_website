"""Private Flipkart operations dashboard; deliberately separate from Django admin."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.paginator import Paginator
from django.db.models import Count, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from .forms import DashboardLoginForm, FlipkartReportUploadForm
from .models import FlipkartOrder, FlipkartReportImport, FlipkartReturn, FlipkartSettlementLine
from .services.flipkart_reports import FlipkartReportError, import_report


def staff_dashboard_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('admin_dashboard_login')}?next={request.get_full_path()}")
        if not request.user.is_active or not request.user.is_staff:
            return HttpResponseForbidden("You are not authorised to access this operations dashboard.")
        return view(request, *args, **kwargs)
    return wrapped


def _safe_next(request):
    target = request.POST.get("next") or request.GET.get("next")
    return target if target and url_has_allowed_host_and_scheme(target, {request.get_host()}) else reverse("admin_dashboard_home")


@require_http_methods(["GET", "POST"])
def dashboard_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect(_safe_next(request))
    form = DashboardLoginForm(request, request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect(_safe_next(request))
    return render(request, "store/admin_dashboard/login.html", {"form": form, "next": request.GET.get("next", "")})


@require_POST
def dashboard_logout(request):
    logout(request)
    return redirect("admin_dashboard_login")


def _month_bounds(value):
    if not value:
        return None, None, ""
    try:
        year, month = (int(part) for part in value.split("-", 1))
        start = timezone.make_aware(datetime(year, month, 1))
        end = timezone.make_aware(datetime(year + (month == 12), 1 if month == 12 else month + 1, 1))
        return start, end, value
    except (ValueError, TypeError):
        return None, None, ""


def _amount(queryset, field):
    return queryset.aggregate(value=Sum(field))["value"] or Decimal("0")


def _flipkart_filters(request):
    start, end, selected_month = _month_bounds(request.GET.get("month", ""))
    orders = FlipkartOrder.objects.all()
    returns = FlipkartReturn.objects.all()
    settlements = FlipkartSettlementLine.objects.all()
    if start and end:
        orders = orders.filter(order_date__gte=start, order_date__lt=end)
        returns = returns.filter(approval_date__gte=start, approval_date__lt=end)
        settlements = settlements.filter(payment_date__gte=start, payment_date__lt=end)
    return orders, returns, settlements, selected_month


def _dashboard_metrics(request):
    orders, returns, settlements, selected_month = _flipkart_filters(request)
    operational_items = orders.count()
    return_items = returns.aggregate(value=Sum("quantity"))["value"] or 0
    sold_items = orders.aggregate(value=Sum("quantity"))["value"] or 0
    return_rate = (return_items / sold_items * 100) if sold_items else 0
    fees = sum(abs(_amount(settlements, name)) for name in ("marketplace_fee", "taxes", "offer_adjustment", "protection_fund"))
    active_returns = returns.exclude(status__iexact="completed").exclude(status__iexact="cancelled").count()
    unmatched_returns = returns.exclude(order_item_id__in=FlipkartOrder.objects.values("order_item_id")).count()
    statuses = list(orders.values("status").annotate(total=Count("id")).order_by("-total", "status")[:8])
    return {
        "selected_month": selected_month,
        "metrics": {
            "order_items": operational_items,
            "sold_items": sold_items,
            "gross_sales": _amount(settlements, "sale_amount"),
            "settled": _amount(settlements, "bank_settlement"),
            "refunds": abs(_amount(settlements, "refund_amount")),
            "fees": fees,
            "return_items": return_items,
            "return_rate": return_rate,
            "active_returns": active_returns,
            "unmatched_returns": unmatched_returns,
        },
        "statuses": statuses,
        # Earlier versions accepted header-only Flipkart exports. Keep those
        # audit records in the database, but do not present them as completed
        # data imports in the operational workspace.
        "imports": FlipkartReportImport.objects.filter(rows_seen__gt=0).select_related("imported_by")[:8],
    }


@staff_dashboard_required
def dashboard_home(request):
    context = _dashboard_metrics(request)
    settlements = FlipkartSettlementLine.objects.exclude(payment_date__isnull=True).order_by("payment_date")
    months = defaultdict(lambda: {"sale": Decimal("0"), "settled": Decimal("0"), "refund": Decimal("0"), "lines": 0})
    for line in settlements:
        key = line.payment_date.strftime("%Y-%m")
        months[key]["sale"] += line.sale_amount
        months[key]["settled"] += line.bank_settlement
        months[key]["refund"] += abs(line.refund_amount)
        months[key]["lines"] += 1
    context["monthly_rows"] = [{"month": key, **values} for key, values in sorted(months.items(), reverse=True)[:12]]
    context["available_months"] = list(reversed(sorted(months)))[:24]
    return render(request, "store/admin_dashboard/home.html", context)


@staff_dashboard_required
@require_http_methods(["GET", "POST"])
def dashboard_upload(request):
    form = FlipkartReportUploadForm(request.POST or None, request.FILES or None)
    results = []
    if request.method == "POST" and form.is_valid():
        for report in form.cleaned_data["reports"]:
            try:
                record = import_report(report, user=request.user)
                results.append(("success", f"{record.filename}: imported {record.rows_seen} rows ({record.rows_created} new, {record.rows_updated} refreshed)."))
            except FlipkartReportError as exc:
                results.append(("error", f"{report.name}: {exc}"))
        if any(kind == "success" for kind, _ in results):
            messages.success(request, "Upload processing completed. Review the per-file results below.")
    return render(request, "store/admin_dashboard/upload.html", {
        "form": form, "results": results,
        "imports": FlipkartReportImport.objects.filter(rows_seen__gt=0).select_related("imported_by")[:25],
    })


def _page(request, queryset):
    return Paginator(queryset, 40).get_page(request.GET.get("page"))


@staff_dashboard_required
def dashboard_orders(request):
    query = request.GET.get("q", "").strip()
    orders = FlipkartOrder.objects.all()
    if query:
        from django.db.models import Q
        orders = orders.filter(Q(order_id__icontains=query) | Q(order_item_id__icontains=query) | Q(sku__icontains=query) | Q(product_title__icontains=query))
    return render(request, "store/admin_dashboard/orders.html", {"page_obj": _page(request, orders), "q": query})


@staff_dashboard_required
def dashboard_returns(request):
    query = request.GET.get("q", "").strip()
    returns = FlipkartReturn.objects.all()
    if query:
        from django.db.models import Q
        returns = returns.filter(Q(return_id__icontains=query) | Q(order_item_id__icontains=query) | Q(sku__icontains=query) | Q(product_title__icontains=query))
    return render(request, "store/admin_dashboard/returns.html", {"page_obj": _page(request, returns), "q": query})


@staff_dashboard_required
def dashboard_settlements(request):
    query = request.GET.get("q", "").strip()
    lines = FlipkartSettlementLine.objects.all()
    if query:
        from django.db.models import Q
        lines = lines.filter(Q(neft_id__icontains=query) | Q(order_id__icontains=query) | Q(order_item_id__icontains=query) | Q(sku__icontains=query))
    return render(request, "store/admin_dashboard/settlements.html", {"page_obj": _page(request, lines), "q": query})
