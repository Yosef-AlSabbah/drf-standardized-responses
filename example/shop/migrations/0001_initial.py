"""Create the products, with a few to start with."""

from django.db import migrations, models


def add_products(apps, schema_editor):
    """Add products for the demonstration."""
    product = apps.get_model("shop", "Product")
    for number, name in enumerate(["Olive oil", "Za'atar", "Dates", "Soap"]):
        product.objects.create(name=name, stock=number)


class Migration(migrations.Migration):
    """Initial migration."""

    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Product",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=50, unique=True)),
                ("stock", models.PositiveIntegerField(default=0)),
            ],
            options={"ordering": ["id"]},
        ),
        migrations.RunPython(add_products, migrations.RunPython.noop),
    ]
