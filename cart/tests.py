from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from decimal import Decimal

from .models import Product, Category, Order, OrderItem, SizeVariation, ColourVariation
from .utils import get_or_set_order_session

User = get_user_model()


class ProductModelTest(TestCase):
    """Product 模型的测试"""

    def setUp(self):
        self.category = Category.objects.create(name='Test Category')
        self.size = SizeVariation.objects.create(name='M')
        self.colour = ColourVariation.objects.create(name='Red')

    def test_save_method_generates_slug(self):
        """测试 save 方法自动生成 slug"""
        product = Product.objects.create(
            title='Test Product',
            description='Test Description',
            price=Decimal('1000.00'),
            stock=10,
            active=True
        )
        product.available_sizes.add(self.size)
        product.available_colours.add(self.colour)

        self.assertEqual(product.slug, 'test-product')

    def test_save_method_preserves_existing_slug(self):
        """测试 save 方法不会覆盖已有的 slug"""
        product = Product.objects.create(
            title='Test Product',
            description='Test Description',
            price=Decimal('1000.00'),
            stock=10,
            active=True,
            slug='custom-slug'
        )
        product.available_sizes.add(self.size)
        product.available_colours.add(self.colour)

        product.title = 'New Title'
        product.save()

        self.assertEqual(product.slug, 'custom-slug')

    def test_in_stock_property_with_stock(self):
        """测试 in_stock 属性 - 有库存时返回 True"""
        product = Product.objects.create(
            title='In Stock Product',
            description='Test',
            price=Decimal('1000.00'),
            stock=5,
            active=True
        )
        product.available_sizes.add(self.size)
        product.available_colours.add(self.colour)

        self.assertTrue(product.in_stock)

    def test_in_stock_property_without_stock(self):
        """测试 in_stock 属性 - 无库存时返回 False"""
        product = Product.objects.create(
            title='Out of Stock Product',
            description='Test',
            price=Decimal('1000.00'),
            stock=0,
            active=True
        )
        product.available_sizes.add(self.size)
        product.available_colours.add(self.colour)

        self.assertFalse(product.in_stock)

    def test_get_price_method(self):
        """测试 get_price 方法正确格式化价格"""
        product = Product.objects.create(
            title='Price Test Product',
            description='Test',
            price=Decimal('1250.00'),
            stock=10,
            active=True
        )
        product.available_sizes.add(self.size)
        product.available_colours.add(self.colour)

        # price 存储的是分，1250 / 100 = 12.50
        self.assertEqual(product.get_price(), '12.50')

    def test_get_price_method_with_zero(self):
        """测试 get_price 方法处理价格为0的情况"""
        product = Product.objects.create(
            title='Free Product',
            description='Test',
            price=Decimal('0.00'),
            stock=10,
            active=True
        )
        product.available_sizes.add(self.size)
        product.available_colours.add(self.colour)

        self.assertEqual(product.get_price(), '0.00')


class OrderAndOrderItemTest(TestCase):
    """Order 和 OrderItem 关联计算的测试"""

    def setUp(self):
        self.category = Category.objects.create(name='Test Category')
        self.size = SizeVariation.objects.create(name='M')
        self.colour = ColourVariation.objects.create(name='Red')

        self.product1 = Product.objects.create(
            title='Product 1',
            description='Test',
            price=Decimal('1000.00'),
            stock=10,
            active=True
        )
        self.product1.available_sizes.add(self.size)
        self.product1.available_colours.add(self.colour)

        self.product2 = Product.objects.create(
            title='Product 2',
            description='Test',
            price=Decimal('2000.00'),
            stock=5,
            active=True
        )
        self.product2.available_sizes.add(self.size)
        self.product2.available_colours.add(self.colour)

        self.order = Order.objects.create()

    def test_order_item_raw_total_price(self):
        """测试 OrderItem 的原始总价计算"""
        order_item = OrderItem.objects.create(
            order=self.order,
            product=self.product1,
            quantity=3,
            size=self.size,
            colour=self.colour
        )

        # 1000 * 3 = 3000
        self.assertEqual(order_item.get_raw_total_item_price(), Decimal('3000.00'))

    def test_order_item_formatted_total_price(self):
        """测试 OrderItem 的格式化总价"""
        order_item = OrderItem.objects.create(
            order=self.order,
            product=self.product1,
            quantity=2,
            size=self.size,
            colour=self.colour
        )

        # 1000 * 2 = 2000, 2000 / 100 = 20.00
        self.assertEqual(order_item.get_total_item_price(), '20.00')

    def test_order_subtotal_with_single_item(self):
        """测试订单小计 - 单个商品项"""
        OrderItem.objects.create(
            order=self.order,
            product=self.product1,
            quantity=2,
            size=self.size,
            colour=self.colour
        )

        # 1000 * 2 = 2000
        self.assertEqual(self.order.get_raw_subtotal(), 2000.0)
        self.assertEqual(self.order.get_subtotal(), '20.00')

    def test_order_subtotal_with_multiple_items(self):
        """测试订单小计 - 多个商品项正确累加"""
        OrderItem.objects.create(
            order=self.order,
            product=self.product1,
            quantity=2,
            size=self.size,
            colour=self.colour
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product2,
            quantity=1,
            size=self.size,
            colour=self.colour
        )

        # (1000 * 2) + (2000 * 1) = 4000
        self.assertEqual(self.order.get_raw_subtotal(), 4000.0)
        self.assertEqual(self.order.get_subtotal(), '40.00')

    def test_order_total(self):
        """测试订单总价"""
        OrderItem.objects.create(
            order=self.order,
            product=self.product1,
            quantity=1,
            size=self.size,
            colour=self.colour
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product2,
            quantity=2,
            size=self.size,
            colour=self.colour
        )

        # 1000 + (2000 * 2) = 5000, 5000 / 100 = 50.00
        self.assertEqual(self.order.get_raw_total(), 5000.0)
        self.assertEqual(self.order.get_total(), '50.00')

    def test_order_reference_number(self):
        """测试订单参考号生成"""
        self.assertEqual(self.order.reference_number, f'ORDER-{self.order.pk}')

    def test_empty_order_subtotal(self):
        """测试空订单的小计为0"""
        self.assertEqual(self.order.get_raw_subtotal(), 0)
        self.assertEqual(self.order.get_subtotal(), '0.00')


class GetOrSetOrderSessionTest(TestCase):
    """get_or_set_order_session 函数的测试"""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Test Category')
        self.size = SizeVariation.objects.create(name='M')
        self.colour = ColourVariation.objects.create(name='Red')

    def test_create_new_order_when_no_session(self):
        """测试 session 中没有 order_id 时创建新订单"""
        request = self.factory.get('/')
        request.session = {}
        request.user = self.user

        order = get_or_set_order_session(request)

        self.assertIsNotNone(order)
        self.assertIsNotNone(order.id)
        self.assertEqual(request.session['order_id'], order.id)

    def test_retrieve_existing_order_from_session(self):
        """测试 session 中有 order_id 时能取回对应订单"""
        existing_order = Order.objects.create()

        request = self.factory.get('/')
        request.session = {'order_id': existing_order.id}
        request.user = self.user

        order = get_or_set_order_session(request)

        self.assertEqual(order.id, existing_order.id)
        self.assertEqual(request.session['order_id'], existing_order.id)

    def test_create_new_order_when_ordered_true(self):
        """测试当订单已 ordered=True 时创建新订单"""
        existing_order = Order.objects.create(ordered=True)

        request = self.factory.get('/')
        request.session = {'order_id': existing_order.id}
        request.user = self.user

        order = get_or_set_order_session(request)

        # 因为 ordered=True，会创建新订单
        self.assertNotEqual(order.id, existing_order.id)
        self.assertFalse(order.ordered)

    def test_associate_order_with_authenticated_user(self):
        """测试用户登录后将订单关联到用户"""
        request = self.factory.get('/')
        request.session = {}
        request.user = self.user

        order = get_or_set_order_session(request)

        self.assertEqual(order.user, self.user)

    def test_associate_existing_order_with_user_on_login(self):
        """测试已存在的订单在用户登录后关联到用户"""
        order = Order.objects.create()  # 无用户的订单

        request = self.factory.get('/')
        request.session = {'order_id': order.id}
        request.user = self.user

        updated_order = get_or_set_order_session(request)

        self.assertEqual(updated_order.id, order.id)
        self.assertEqual(updated_order.user, self.user)

    def test_do_not_change_user_if_already_set(self):
        """测试订单已有用户时不改变用户"""
        another_user = User.objects.create_user(
            username='anotheruser',
            email='another@example.com',
            password='testpass123'
        )
        order = Order.objects.create(user=another_user)

        request = self.factory.get('/')
        request.session = {'order_id': order.id}
        request.user = self.user

        updated_order = get_or_set_order_session(request)

        self.assertEqual(updated_order.user, another_user)

    def test_anonymous_user_creates_order_without_user(self):
        """测试匿名用户创建没有关联用户的订单"""
        from django.contrib.auth.models import AnonymousUser

        request = self.factory.get('/')
        request.session = {}
        request.user = AnonymousUser()

        order = get_or_set_order_session(request)

        self.assertIsNone(order.user)
        self.assertIsNotNone(order.id)
