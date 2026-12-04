from django.db import migrations, models

import store.models


class Migration(migrations.Migration):
    dependencies = [("store", "0017_productvariant_cartitem_variant_orderitem_variant")]

    operations = [
        migrations.CreateModel(
            name="RequestThrottle",
            fields=[
                ("key", models.CharField(editable=False, max_length=64, primary_key=True, serialize=False)),
                ("attempts", models.PositiveSmallIntegerField(default=0)),
                ("window_started_at", models.DateTimeField()),
                ("expires_at", models.DateTimeField(db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"verbose_name": "request throttle", "verbose_name_plural": "request throttles"},
        ),
        migrations.AlterField(
            model_name="product",
            name="image",
            field=models.ImageField(blank=True, null=True, upload_to="products/", validators=[store.models.validate_product_upload]),
        ),
        migrations.AlterField(
            model_name="productimage",
            name="image",
            field=models.ImageField(blank=True, null=True, upload_to="products/gallery/", validators=[store.models.validate_product_upload]),
        ),
    ]
