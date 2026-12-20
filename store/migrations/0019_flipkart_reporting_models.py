# Generated manually for the private Flipkart reporting dashboard.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0018_requestthrottle_product_upload_validation"),
    ]

    operations = [
        migrations.CreateModel(
            name="FlipkartOrder",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("order_item_id", models.CharField(max_length=80, unique=True)),
                ("order_id", models.CharField(db_index=True, max_length=80)),
                ("status", models.CharField(db_index=True, max_length=48)),
                ("sku", models.CharField(blank=True, db_index=True, max_length=100)),
                ("product_title", models.CharField(blank=True, max_length=500)),
                ("quantity", models.PositiveIntegerField(default=0)),
                ("fulfilment_source", models.CharField(blank=True, max_length=60)),
                ("fulfilment_type", models.CharField(blank=True, max_length=60)),
                ("logistics_partner", models.CharField(blank=True, max_length=100)),
                ("tracking_id", models.CharField(blank=True, max_length=100)),
                ("order_date", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("approval_date", models.DateTimeField(blank=True, null=True)),
                ("dispatch_date", models.DateTimeField(blank=True, null=True)),
                ("delivery_date", models.DateTimeField(blank=True, null=True)),
                ("cancellation_date", models.DateTimeField(blank=True, null=True)),
                ("cancellation_reason", models.CharField(blank=True, max_length=240)),
                ("return_id", models.CharField(blank=True, db_index=True, max_length=100)),
                ("return_reason", models.CharField(blank=True, max_length=240)),
                ("return_status", models.CharField(blank=True, max_length=80)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["-order_date", "-id"]},
        ),
        migrations.CreateModel(
            name="FlipkartReturn",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("return_id", models.CharField(max_length=100, unique=True)),
                ("order_item_id", models.CharField(db_index=True, max_length=80)),
                ("status", models.CharField(db_index=True, max_length=80)),
                ("reason", models.CharField(blank=True, max_length=240)),
                ("sub_reason", models.CharField(blank=True, max_length=240)),
                ("return_type", models.CharField(blank=True, max_length=80)),
                ("result", models.CharField(blank=True, max_length=80)),
                ("expectation", models.CharField(blank=True, max_length=80)),
                ("sku", models.CharField(blank=True, db_index=True, max_length=100)),
                ("product_title", models.CharField(blank=True, max_length=500)),
                ("quantity", models.PositiveIntegerField(default=0)),
                ("requested_date", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("approval_date", models.DateTimeField(blank=True, null=True)),
                ("completion_date", models.DateTimeField(blank=True, null=True)),
                ("cancellation_date", models.DateTimeField(blank=True, null=True)),
                ("cancellation_reason", models.CharField(blank=True, max_length=240)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["-approval_date", "-id"]},
        ),
        migrations.CreateModel(
            name="FlipkartSettlementLine",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("line_hash", models.CharField(editable=False, max_length=64, unique=True)),
                ("order_id", models.CharField(blank=True, db_index=True, max_length=80)),
                ("order_item_id", models.CharField(blank=True, db_index=True, max_length=80)),
                ("neft_id", models.CharField(blank=True, db_index=True, max_length=140)),
                ("payment_date", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("order_date", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("sku", models.CharField(blank=True, db_index=True, max_length=100)),
                ("quantity", models.PositiveIntegerField(default=0)),
                ("sale_amount", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("offer_amount", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("marketplace_fee", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("taxes", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("offer_adjustment", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("protection_fund", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("refund_amount", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("bank_settlement", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("imported_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-payment_date", "-id"]},
        ),
        migrations.CreateModel(
            name="FlipkartReportImport",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("filename", models.CharField(max_length=255)),
                ("file_hash", models.CharField(editable=False, max_length=64, unique=True)),
                ("report_type", models.CharField(choices=[("orders", "Orders"), ("returns", "Returns"), ("settlement", "Settlement / payment")], max_length=16)),
                ("rows_seen", models.PositiveIntegerField(default=0)),
                ("rows_created", models.PositiveIntegerField(default=0)),
                ("rows_updated", models.PositiveIntegerField(default=0)),
                ("rows_skipped", models.PositiveIntegerField(default=0)),
                ("imported_at", models.DateTimeField(auto_now_add=True)),
                ("imported_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="flipkart_imports", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-imported_at"]},
        ),
    ]
