"""Safe, idempotent import of the Flipkart XLSX reports used by the dashboard."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
import re

from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook

from store.models import FlipkartOrder, FlipkartReportImport, FlipkartReturn, FlipkartSettlementLine


class FlipkartReportError(ValueError):
    pass


def _normalise(value):
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _text(value):
    return str(value or "").strip().strip('"')


def _decimal(value):
    try:
        return Decimal(str(value or 0).replace(",", "").strip() or "0")
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _integer(value):
    try:
        return max(0, int(Decimal(str(value or 0))))
    except (InvalidOperation, ValueError):
        return 0


def _date(value):
    if not value or str(value).strip().upper() in {"NA", "NOT AVAILABLE"}:
        return None
    if isinstance(value, datetime):
        return timezone.make_aware(value) if timezone.is_naive(value) else value
    for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return timezone.make_aware(datetime.strptime(str(value).split(".")[0], pattern))
        except ValueError:
            continue
    return None


def _cell(row, headers, *names):
    for name in names:
        index = headers.get(_normalise(name))
        if index is not None and index < len(row):
            return row[index]
    return ""


def _headers(row):
    # A Flipkart export occasionally has duplicated headings. The first one is
    # the meaningful order-level column, and duplicate fields are not used.
    result = {}
    for index, value in enumerate(row):
        key = _normalise(value)
        if key and key not in result:
            result[key] = index
    return result


def _worksheet(workbook, name):
    try:
        sheet = workbook[name]
    except KeyError as exc:
        raise FlipkartReportError(f"The workbook does not contain the expected '{name}' sheet.") from exc
    # Flipkart exports can incorrectly declare their used range as A1 even
    # though the XML contains many rows. Read-only openpyxl trusts that range.
    sheet.reset_dimensions()
    return sheet


def _detect(workbook):
    names = set(workbook.sheetnames)
    if "Returns" in names:
        return FlipkartReportImport.ReportType.RETURNS
    if "Summary of report" in names and "Orders" in names:
        return FlipkartReportImport.ReportType.SETTLEMENT
    if "Orders" in names:
        return FlipkartReportImport.ReportType.ORDERS
    raise FlipkartReportError("This is not a recognised Flipkart Orders, Returns, or Settlement XLSX export.")


def _import_orders(workbook):
    rows = _worksheet(workbook, "Orders").iter_rows(values_only=True)
    header_row = next(rows, None)
    if not header_row:
        raise FlipkartReportError("The Orders sheet is empty.")
    headers = _headers(header_row)
    required = {"order_item_id", "order_id", "order_item_status"}
    if not required.issubset(headers):
        raise FlipkartReportError("This Orders sheet does not have the required Flipkart operational-order columns.")
    created = updated = skipped = seen = 0
    for row in rows:
        item_id = _text(_cell(row, headers, "order_item_id"))
        order_id = _text(_cell(row, headers, "order_id"))
        if not item_id or not order_id:
            skipped += 1
            continue
        seen += 1
        defaults = {
            "order_id": order_id, "status": _text(_cell(row, headers, "order_item_status")),
            "sku": _text(_cell(row, headers, "sku")).replace("SKU:", "").strip(),
            "product_title": _text(_cell(row, headers, "product_title")),
            "quantity": _integer(_cell(row, headers, "quantity")),
            "fulfilment_source": _text(_cell(row, headers, "fulfilment_source")),
            "fulfilment_type": _text(_cell(row, headers, "fulfilment_type")),
            "logistics_partner": _text(_cell(row, headers, "delivery_logistics_partner")),
            "tracking_id": _text(_cell(row, headers, "delivery_tracking_id")),
            "order_date": _date(_cell(row, headers, "order_date")),
            "approval_date": _date(_cell(row, headers, "order_approval_date")),
            "dispatch_date": _date(_cell(row, headers, "dispatched_date")),
            "delivery_date": _date(_cell(row, headers, "order_delivery_date")),
            "cancellation_date": _date(_cell(row, headers, "order_cancellation_date")),
            "cancellation_reason": _text(_cell(row, headers, "cancellation_reason", "cancellation_sub_reason")),
            "return_id": _text(_cell(row, headers, "return_id")),
            "return_reason": _text(_cell(row, headers, "return_reason", "return_sub_reason")),
            "return_status": _text(_cell(row, headers, "item_return_status")),
        }
        _, was_created = FlipkartOrder.objects.update_or_create(order_item_id=item_id, defaults=defaults)
        created += int(was_created)
        updated += int(not was_created)
    if not seen:
        raise FlipkartReportError(
            "This Orders export contains no order records for its selected Flipkart reporting period. "
            "Nothing was imported."
        )
    return seen, created, updated, skipped


def _import_returns(workbook):
    rows = _worksheet(workbook, "Returns").iter_rows(values_only=True)
    header_row = next(rows, None)
    if not header_row:
        raise FlipkartReportError("The Returns sheet is empty.")
    headers = _headers(header_row)
    required = {"return_id", "order_item_id", "return_status"}
    if not required.issubset(headers):
        raise FlipkartReportError("This Returns sheet does not have the required Flipkart return columns.")
    created = updated = skipped = seen = 0
    for row in rows:
        return_id = _text(_cell(row, headers, "return_id"))
        item_id = _text(_cell(row, headers, "order_item_id"))
        if not return_id or not item_id:
            skipped += 1
            continue
        seen += 1
        defaults = {
            "order_item_id": item_id, "status": _text(_cell(row, headers, "return_status")),
            "reason": _text(_cell(row, headers, "return_reason")),
            "sub_reason": _text(_cell(row, headers, "return_sub_reason")),
            "return_type": _text(_cell(row, headers, "return_type")),
            "result": _text(_cell(row, headers, "return_result")),
            "expectation": _text(_cell(row, headers, "return_expectation")),
            "sku": _text(_cell(row, headers, "sku")).replace("SKU:", "").strip(),
            "product_title": _text(_cell(row, headers, "product_title")),
            "quantity": _integer(_cell(row, headers, "quantity")),
            "requested_date": _date(_cell(row, headers, "return_requested_date")),
            "approval_date": _date(_cell(row, headers, "return_approval_date")),
            "completion_date": _date(_cell(row, headers, "return_completion_date")),
            "cancellation_date": _date(_cell(row, headers, "return_cancellation_date")),
            "cancellation_reason": _text(_cell(row, headers, "return_cancellation_reason")),
        }
        _, was_created = FlipkartReturn.objects.update_or_create(return_id=return_id, defaults=defaults)
        created += int(was_created)
        updated += int(not was_created)
    if not seen:
        raise FlipkartReportError(
            "This Returns export contains no return records for its selected Flipkart reporting period. "
            "Nothing was imported."
        )
    return seen, created, updated, skipped


def _import_settlement(workbook):
    rows = _worksheet(workbook, "Orders").iter_rows(values_only=True)
    # Settlement exports use two heading rows followed by a blank line.
    _group_heading = next(rows, None)
    header_row = next(rows, None)
    _blank_row = next(rows, None)
    if not header_row:
        raise FlipkartReportError("The settlement Orders sheet is empty.")
    headers = _headers(header_row)
    if not {"order id", "order item id", "bank settlement value (rs.)"}.issubset(headers):
        raise FlipkartReportError("This settlement export does not have the expected payment columns.")
    created = updated = skipped = seen = 0
    for row in rows:
        item_id = _text(_cell(row, headers, "order item id"))
        neft_id = _text(_cell(row, headers, "neft id"))
        payment_date = _date(_cell(row, headers, "payment date"))
        # Ignore subtotal/footer rows and blank formatting rows.
        if not item_id and not neft_id:
            skipped += 1
            continue
        seen += 1
        raw = "|".join(str(value or "") for value in row)
        line_hash = sha256(raw.encode("utf-8")).hexdigest()
        defaults = {
            "order_id": _text(_cell(row, headers, "order id")), "order_item_id": item_id,
            "neft_id": neft_id, "payment_date": payment_date,
            "order_date": _date(_cell(row, headers, "order date")),
            "sku": _text(_cell(row, headers, "seller sku")).replace("SKU:", "").strip(),
            "quantity": _integer(_cell(row, headers, "quantity")),
            "sale_amount": _decimal(_cell(row, headers, "sale amount (rs.)")),
            "offer_amount": _decimal(_cell(row, headers, "total offer amount (rs.)")),
            "marketplace_fee": _decimal(_cell(row, headers, "marketplace fee (rs.) = sum (v:ai)")),
            "taxes": _decimal(_cell(row, headers, "taxes (rs.)")),
            "offer_adjustment": _decimal(_cell(row, headers, "offer adjustments (rs.)")),
            "protection_fund": _decimal(_cell(row, headers, "protection fund (rs.)")),
            "refund_amount": _decimal(_cell(row, headers, "refund (rs.)")),
            "bank_settlement": _decimal(_cell(row, headers, "bank settlement value (rs.) = sum(j:r)")),
        }
        _, was_created = FlipkartSettlementLine.objects.update_or_create(line_hash=line_hash, defaults=defaults)
        created += int(was_created)
        updated += int(not was_created)
    if not seen:
        raise FlipkartReportError(
            "This Settlement export contains no financial ledger rows for its selected Flipkart reporting period. "
            "Nothing was imported."
        )
    return seen, created, updated, skipped


def import_report(uploaded_file, *, user):
    """Validate then atomically import one Flipkart XLSX upload."""
    if not uploaded_file.name.lower().endswith(".xlsx"):
        raise FlipkartReportError("Upload a Flipkart .xlsx export.")
    content = uploaded_file.read()
    if not content or len(content) > 20 * 1024 * 1024:
        raise FlipkartReportError("The report must be a non-empty XLSX file of 20 MB or less.")
    file_hash = sha256(content).hexdigest()
    if FlipkartReportImport.objects.filter(file_hash=file_hash, rows_seen__gt=0).exists():
        raise FlipkartReportError("This exact report was already imported. Duplicate data was not added.")
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:
        raise FlipkartReportError("The uploaded file is not a readable XLSX workbook.") from exc
    try:
        report_type = _detect(workbook)
        with transaction.atomic():
            # Older versions recorded header-only files as successful imports.
            # Retain their audit row unless a retry successfully imports data.
            previous_empty = FlipkartReportImport.objects.filter(file_hash=file_hash, rows_seen=0).first()
            if report_type == FlipkartReportImport.ReportType.ORDERS:
                counts = _import_orders(workbook)
            elif report_type == FlipkartReportImport.ReportType.RETURNS:
                counts = _import_returns(workbook)
            else:
                counts = _import_settlement(workbook)
            if previous_empty:
                previous_empty.delete()
            return FlipkartReportImport.objects.create(
                filename=uploaded_file.name[:255], file_hash=file_hash, report_type=report_type,
                imported_by=user, rows_seen=counts[0], rows_created=counts[1],
                rows_updated=counts[2], rows_skipped=counts[3],
            )
    finally:
        workbook.close()
