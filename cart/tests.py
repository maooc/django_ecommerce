from unittest.mock import Mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db.models.signals import post_save
from django.test import TestCase
from django.test.client import RequestFactory

from core.models import Customer
from core.signals import post_save_user_receiver

from .models import Product, Order, OrderItem, Category, SizeVariation, ColourVariation
from .utils import get_or_set_order_session

User = get_user_model()


class ProductModelTests(TestCase):

    def setUp(self):
        self.category = Category.objects.create(name='Test Category')
        self.base_product_data = {
            'title': 'Test Product',
            'description': 'Test description',
            'primary_category': self.category,
        }

    def test_slug_auto_generated_on_save(self):
        product = Product.objects.create(**self.base_product_data, price=9999, stock=10)
        self.assertEqual(product.slug, 'test-product')

    def test_slug_not_overwritten_if_exists(self):
        product = Product.objects.create(
            **self.base_product_data,
            price=9999,
            stock=10,
            slug='custom-slug'
        )
        self.assertEqual(product.slug, 'custom-slug')

    def test_in_stock_property_with_positive_stock(self):
        product = Product.objects.create(**self.base_product_data, price=9999, stock=5)
        self.assertTrue(product.in_stock)

    def test_in_stock_property_with_zero_stock(self):
        product = Product.objects.create(**self.base_product_data, price=9999, stock=0)
        self.assertFalse(product.in_stock)

    def test_in_stock_property_with_negative_stock(self):
        product = Product.objects.create(**self.base_product_data, price=9999, stock=-1)
        self.assertFalse(product.in_stock)

    def test_get_price_formats_correctly(self):
        product = Product.objects.create(**self.base_product_data, price=1000, stock=10)
        self.assertEqual(product.get_price(), '10.00')

    def test_get_price_with_decimal_values(self):
        product = Product.objects.create(**self.base_product_data, price=1599, stock=10)
        self.assertEqual(product.get_price(), '15.99')


class OrderItemModelTests(TestCase):

    def setUp(self):
        self.category = Category.objects.create(name='Test Category')
        self.size = SizeVariation.objects.create(name='M')
        self.colour = ColourVariation.objects.create(name='Black')
        self.product = Product.objects.create(
            title='Test Product',
            description='Test description',
            price=1000,
            stock=10,
            primary_category=self.category,
        )
        self.order = Order.objects.create()

    def test_order_item_total_price_calculation(self):
        order_item = OrderItem.objects.create(
            product=self.product,
            order=self.order,
            quantity=2,
            size=self.size,
            colour=self.colour,
        )
        self.assertEqual(order_item.get_raw_total_item_price(), 2000)
        self.assertEqual(order_item.get_total_item_price(), '20.00')


class OrderModelTests(TestCase):

    def setUp(self):
        self.category = Category.objects.create(name='Test Category')
        self.size = SizeVariation.objects.create(name='M')
        self.colour = ColourVariation.objects.create(name='Black')
        self.product1 = Product.objects.create(
            title='Product 1',
            description='Test description',
            price=1000,
            stock=10,
            primary_category=self.category,
        )
        self.product2 = Product.objects.create(
            title='Product 2',
            description='Test description',
            price=500,
            stock=10,
            primary_category=self.category,
        )
        self.order = Order.objects.create()

    def test_empty_order_subtotal(self):
        self.assertEqual(self.order.get_raw_subtotal(), 0)
        self.assertEqual(self.order.get_subtotal(), '0.00')

    def test_single_item_order_subtotal(self):
        OrderItem.objects.create(
            product=self.product1,
            order=self.order,
            quantity=1,
            size=self.size,
            colour=self.colour,
        )
        self.assertEqual(self.order.get_raw_subtotal(), 1000)
        self.assertEqual(self.order.get_subtotal(), '10.00')

    def test_multiple_items_order_subtotal(self):
        OrderItem.objects.create(
            product=self.product1,
            order=self.order,
            quantity=2,
            size=self.size,
            colour=self.colour,
        )
        OrderItem.objects.create(
            product=self.product2,
            order=self.order,
            quantity=3,
            size=self.size,
            colour=self.colour,
        )
        self.assertEqual(self.order.get_raw_subtotal(), 2 * 1000 + 3 * 500)
        self.assertEqual(self.order.get_subtotal(), '35.00')

    def test_order_total_matches_subtotal(self):
        OrderItem.objects.create(
            product=self.product1,
            order=self.order,
            quantity=2,
            size=self.size,
            colour=self.colour,
        )
        self.assertEqual(self.order.get_raw_total(), self.order.get_raw_subtotal())
        self.assertEqual(self.order.get_total(), self.order.get_subtotal())

    def test_empty_order_total(self):
        self.assertEqual(self.order.get_raw_total(), 0)
        self.assertEqual(self.order.get_total(), '0.00')

    def test_single_item_order_total(self):
        OrderItem.objects.create(
            product=self.product1,
            order=self.order,
            quantity=1,
            size=self.size,
            colour=self.colour,
        )
        self.assertEqual(self.order.get_raw_total(), 1000)
        self.assertEqual(self.order.get_total(), '10.00')

    def test_multiple_items_order_total_with_different_quantities(self):
        OrderItem.objects.create(
            product=self.product1,
            order=self.order,
            quantity=1,
            size=self.size,
            colour=self.colour,
        )
        OrderItem.objects.create(
            product=self.product2,
            order=self.order,
            quantity=1,
            size=self.size,
            colour=self.colour,
        )
        self.assertEqual(self.order.get_raw_total(), 1000 + 500)
        self.assertEqual(self.order.get_total(), '15.00')

    def test_multiple_items_order_total_with_high_quantities(self):
        OrderItem.objects.create(
            product=self.product1,
            order=self.order,
            quantity=10,
            size=self.size,
            colour=self.colour,
        )
        OrderItem.objects.create(
            product=self.product2,
            order=self.order,
            quantity=20,
            size=self.size,
            colour=self.colour,
        )
        expected_raw_total = 10 * 1000 + 20 * 500
        self.assertEqual(self.order.get_raw_total(), expected_raw_total)
        self.assertEqual(self.order.get_total(), '200.00')

    def test_reference_number_property(self):
        self.assertEqual(self.order.reference_number, f'ORDER-{self.order.pk}')


class GetOrSetOrderSessionTests(TestCase):

    def setUp(self):
        post_save.disconnect(post_save_user_receiver, sender=User)
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        Customer.objects.get_or_create(user=self.user)

    def tearDown(self):
        post_save.connect(post_save_user_receiver, sender=User)

    def test_creates_new_order_when_no_order_id_in_session(self):
        request = self.factory.get('/')
        request.session = {}
        request.user = AnonymousUser()

        order = get_or_set_order_session(request)

        self.assertIsNotNone(order)
        self.assertFalse(order.ordered)
        self.assertIn('order_id', request.session)
        self.assertEqual(request.session['order_id'], order.id)

    def test_retrieves_existing_order_when_order_id_in_session(self):
        existing_order = Order.objects.create(ordered=False)
        request = self.factory.get('/')
        request.session = {'order_id': existing_order.id}
        request.user = AnonymousUser()

        order = get_or_set_order_session(request)

        self.assertEqual(order.id, existing_order.id)
        self.assertEqual(request.session['order_id'], existing_order.id)

    def test_creates_new_order_if_order_id_does_not_exist(self):
        request = self.factory.get('/')
        request.session = {'order_id': 999999}
        request.user = AnonymousUser()

        order = get_or_set_order_session(request)

        self.assertIsNotNone(order)
        self.assertNotEqual(order.id, 999999)
        self.assertFalse(order.ordered)

    def test_associates_order_to_authenticated_user(self):
        order = Order.objects.create(user=None, ordered=False)
        request = self.factory.get('/')
        request.session = {'order_id': order.id}
        request.user = self.user

        result_order = get_or_set_order_session(request)

        self.assertEqual(result_order.user, self.user)
        order.refresh_from_db()
        self.assertEqual(order.user, self.user)

    def test_does_not_change_user_if_order_already_has_user(self):
        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='testpass123'
        )
        Customer.objects.get_or_create(user=other_user)
        order = Order.objects.create(user=other_user, ordered=False)
        request = self.factory.get('/')
        request.session = {'order_id': order.id}
        request.user = self.user

        result_order = get_or_set_order_session(request)

        self.assertEqual(result_order.user, other_user)

    def test_ignores_ordered_orders_in_session(self):
        ordered_order = Order.objects.create(ordered=True)
        request = self.factory.get('/')
        request.session = {'order_id': ordered_order.id}
        request.user = AnonymousUser()

        order = get_or_set_order_session(request)

        self.assertNotEqual(order.id, ordered_order.id)
        self.assertFalse(order.ordered)
