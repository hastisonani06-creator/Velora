from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import CustomUser
from products.models import Category, Product
from cart.models import Cart, CartItem
from orders.models import Order, OrderItem

class EcommerceCoreTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.category = Category.objects.create(name="Clothing", slug="clothing")
        self.product = Product.objects.create(
            category=self.category,
            name="Test T-Shirt",
            price=50.00,
            discount_price=40.00,
            stock=10,
            description="High quality test t-shirt."
        )
        self.customer = CustomUser.objects.create_user(
            username="testcustomer",
            email="test@example.com",
            password="password123",
            first_name="Test",
            last_name="User"
        )
        self.admin = CustomUser.objects.create_user(
            username="adminuser",
            email="admin@example.com",
            password="password123",
            is_staff=True,
            is_superuser=True
        )

    def test_homepage_loads(self):
        response = self.client.get(reverse('products:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test T-Shirt")

    def test_shop_page_search(self):
        response = self.client.get(reverse('products:shop') + '?q=T-Shirt')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test T-Shirt")

    def test_product_detail(self):
        response = self.client.get(reverse('products:detail', kwargs={'slug': self.product.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "40.00")

    def test_add_to_cart_and_checkout(self):
        self.client.login(email="test@example.com", password="password123")
        
        # Add product to cart
        response = self.client.post(reverse('cart:add', kwargs={'product_id': self.product.id}), {'quantity': 2})
        self.assertRedirects(response, reverse('cart:cart'))

        cart = Cart.objects.get(user=self.customer)
        self.assertEqual(cart.total_items, 2)
        self.assertEqual(cart.effective_subtotal, 80.00)

        # Place Order
        checkout_response = self.client.post(reverse('orders:place_order'), {
            'full_name': 'Test User',
            'mobile': '1234567890',
            'email': 'test@example.com',
            'address_line': '123 Test Street',
            'city': 'TestCity',
            'state': 'TestState',
            'pincode': '123456',
            'payment_method': 'COD'
        })
        self.assertEqual(checkout_response.status_code, 302)
        
        # Verify order placed & stock reduced
        self.assertEqual(Order.objects.filter(user=self.customer).count(), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    def test_admin_dashboard_access(self):
        # Non-staff cannot access
        self.client.login(email="test@example.com", password="password123")
        response = self.client.get(reverse('dashboard:home'))
        self.assertNotEqual(response.status_code, 200)

        # Staff can access
        self.client.login(email="admin@example.com", password="password123")
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin Dashboard")
