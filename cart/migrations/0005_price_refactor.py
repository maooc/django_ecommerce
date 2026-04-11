from decimal import Decimal

from django.db import migrations, models


def convert_price_to_dollars(apps, schema_editor):
    Product = apps.get_model('cart', 'Product')
    for product in Product.objects.all():
        product.price = Decimal(str(product.price)) / Decimal('100')
        product.save(update_fields=['price'])


def convert_price_to_cents(apps, schema_editor):
    Product = apps.get_model('cart', 'Product')
    for product in Product.objects.all():
        product.price = product.price * Decimal('100')
        product.save(update_fields=['price'])


class Migration(migrations.Migration):

    dependencies = [
        ('cart', '0004_auto_20200912_1605'),
    ]

    operations = [
        migrations.AlterField(
            model_name='product',
            name='price',
            field=models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=9),
        ),
        migrations.AlterField(
            model_name='payment',
            name='amount',
            field=models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=10),
        ),
        migrations.AlterField(
            model_name='stripepayment',
            name='amount',
            field=models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=10),
        ),
        migrations.RunPython(convert_price_to_dollars, convert_price_to_cents),
    ]
