from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase, RequestFactory

from .models import Product, Order, OrderItem, Category, ColourVariation, SizeVariation
from .utils import get_or_set_order_session

User = get_user_model()


class ProductModelTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            title='Test Product',
            description='Test Description',
            price=Decimal('9999.00'),
            stock=10,
            active=True,
        )

    def test_save_auto_generates_slug(self):
        self.assertEqual(self.product.slug, 'test-product')

    def test_save_does_not_overwrite_existing_slug(self):
        self.product.slug = 'custom-slug'
        self.product.save()
        self.assertEqual(self.product.slug, 'custom-slug')

    def test_in_stock_returns_true_when_stock_positive(self):
        self.assertTrue(self.product.in_stock)

    def test_in_stock_returns_false_when_stock_zero(self):
        self.product.stock = 0
        self.product.save()
        self.assertFalse(self.product.in_stock)

    def test_in_stock_returns_false_when_stock_negative(self):
        self.product.stock = -5
        self.product.save()
        self.assertFalse(self.product.in_stock)

    def test_get_price_formats_correctly(self):
        self.assertEqual(self.product.get_price(), '99.99')

    def test_get_price_with_zero_price(self):
        self.product.price = Decimal('0.00')
        self.product.save()
        self.assertEqual(self.product.get_price(), '0.00')

    def test_get_price_with_small_price(self):
        self.product.price = Decimal('99.00')
        self.product.save()
        self.assertEqual(self.product.get_price(), '0.99')


class OrderItemModelTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            title='Test Product',
            description='Test Description',
            price=Decimal('1000.00'),
            stock=10,
            active=True,
        )
        self.order = Order.objects.create()
        self.colour = ColourVariation.objects.create(name='Red')
        self.size = SizeVariation.objects.create(name='M')

    def test_get_raw_total_item_price(self):
        order_item = OrderItem.objects.create(
            quantity=3,
            product=self.product,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(order_item.get_raw_total_item_price(), Decimal('3000.00'))

    def test_get_total_item_price(self):
        order_item = OrderItem.objects.create(
            quantity=3,
            product=self.product,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(order_item.get_total_item_price(), '30.00')

    def test_get_total_item_price_with_quantity_one(self):
        order_item = OrderItem.objects.create(
            quantity=1,
            product=self.product,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(order_item.get_total_item_price(), '10.00')


class OrderModelTests(TestCase):
    def setUp(self):
        self.product1 = Product.objects.create(
            title='Product 1',
            description='Description 1',
            price=Decimal('1000.00'),
            stock=10,
            active=True,
        )
        self.product2 = Product.objects.create(
            title='Product 2',
            description='Description 2',
            price=Decimal('2500.00'),
            stock=5,
            active=True,
        )
        self.order = Order.objects.create()
        self.colour = ColourVariation.objects.create(name='Blue')
        self.size = SizeVariation.objects.create(name='L')

    def test_reference_number(self):
        self.assertEqual(self.order.reference_number, f'ORDER-{self.order.pk}')

    def test_get_raw_subtotal_with_single_item(self):
        OrderItem.objects.create(
            quantity=2,
            product=self.product1,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(self.order.get_raw_subtotal(), Decimal('2000.00'))

    def test_get_raw_subtotal_with_multiple_items(self):
        OrderItem.objects.create(
            quantity=2,
            product=self.product1,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        OrderItem.objects.create(
            quantity=1,
            product=self.product2,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(self.order.get_raw_subtotal(), Decimal('4500.00'))

    def test_get_subtotal_with_multiple_items(self):
        OrderItem.objects.create(
            quantity=2,
            product=self.product1,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        OrderItem.objects.create(
            quantity=1,
            product=self.product2,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(self.order.get_subtotal(), '45.00')

    def test_get_raw_total_equals_subtotal(self):
        OrderItem.objects.create(
            quantity=3,
            product=self.product1,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(self.order.get_raw_total(), self.order.get_raw_subtotal())

    def test_get_total_with_items(self):
        OrderItem.objects.create(
            quantity=2,
            product=self.product1,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(self.order.get_total(), '20.00')

    def test_get_raw_total_with_multiple_items(self):
        OrderItem.objects.create(
            quantity=2,
            product=self.product1,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        OrderItem.objects.create(
            quantity=1,
            product=self.product2,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(self.order.get_raw_total(), Decimal('4500.00'))

    def test_get_total_with_multiple_items(self):
        OrderItem.objects.create(
            quantity=2,
            product=self.product1,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        OrderItem.objects.create(
            quantity=1,
            product=self.product2,
            order=self.order,
            colour=self.colour,
            size=self.size,
        )
        self.assertEqual(self.order.get_total(), '45.00')

    def test_get_total_with_no_items(self):
        self.assertEqual(self.order.get_raw_total(), 0)
        self.assertEqual(self.order.get_total(), '0.00')

    def test_get_subtotal_with_no_items(self):
        self.assertEqual(self.order.get_raw_subtotal(), 0)
        self.assertEqual(self.order.get_subtotal(), '0.00')


class GetOrSetOrderSessionTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword123',
        )

    def test_creates_new_order_when_no_order_id_in_session(self):
        request = self.factory.get('/')
        request.session = {}
        request.user = AnonymousUser()

        order = get_or_set_order_session(request)

        self.assertIsInstance(order, Order)
        self.assertIsNotNone(order.id)
        self.assertEqual(request.session['order_id'], order.id)
        self.assertFalse(order.ordered)

    def test_retrieves_existing_order_when_order_id_in_session(self):
        existing_order = Order.objects.create()

        request = self.factory.get('/')
        request.session = {'order_id': existing_order.id}
        request.user = AnonymousUser()

        order = get_or_set_order_session(request)

        self.assertEqual(order.id, existing_order.id)
        self.assertEqual(request.session['order_id'], existing_order.id)

    def test_associates_order_with_authenticated_user(self):
        request = self.factory.get('/')
        request.session = {}
        request.user = self.user

        order = get_or_set_order_session(request)

        order.refresh_from_db()
        self.assertEqual(order.user, self.user)

    def test_does_not_change_user_if_already_set(self):
        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='otherpassword123',
        )
        existing_order = Order.objects.create(user=other_user)

        request = self.factory.get('/')
        request.session = {'order_id': existing_order.id}
        request.user = self.user

        order = get_or_set_order_session(request)

        order.refresh_from_db()
        self.assertEqual(order.user, other_user)

    def test_creates_new_order_if_existing_order_is_ordered(self):
        ordered_order = Order.objects.create(ordered=True)

        request = self.factory.get('/')
        request.session = {'order_id': ordered_order.id}
        request.user = AnonymousUser()

        with self.assertRaises(Exception):
            get_or_set_order_session(request)

    def test_get_or_create_returns_existing_unordered_order(self):
        unordered_order = Order.objects.create(ordered=False)

        request = self.factory.get('/')
        request.session = {'order_id': unordered_order.id}
        request.user = AnonymousUser()

        order = get_or_set_order_session(request)

        self.assertEqual(order.id, unordered_order.id)
        self.assertEqual(request.session['order_id'], unordered_order.id)
