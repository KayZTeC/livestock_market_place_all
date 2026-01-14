from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from decimal import Decimal

from item.models import Category, Item
from .models import Offer, Order, Wishlist


class OfferModelTest(TestCase):
    """Tests for Offer model."""
    
    def setUp(self):
        self.buyer = User.objects.create_user(username='buyer', password='testpass123')
        self.seller = User.objects.create_user(username='seller', password='testpass123')
        self.category = Category.objects.create(name='Livestock')
        self.item = Item.objects.create(
            name='Test Cow',
            description='A test cow',
            price=1000.00,
            category=self.category,
            created_by=self.seller,
            is_negotiable=True
        )
        
    def test_offer_creation(self):
        """Test offer can be created."""
        offer = Offer.objects.create(
            item=self.item,
            buyer=self.buyer,
            amount=Decimal('900.00'),
            message='Would you take $900?'
        )
        
        self.assertEqual(offer.status, 'pending')
        self.assertEqual(offer.amount, Decimal('900.00'))
        
    def test_offer_status_choices(self):
        """Test offer status transitions."""
        offer = Offer.objects.create(
            item=self.item,
            buyer=self.buyer,
            amount=Decimal('900.00')
        )
        
        # Accept offer
        offer.accept()
        self.assertEqual(offer.status, 'accepted')


class OrderModelTest(TestCase):
    """Tests for Order model."""
    
    def setUp(self):
        self.buyer = User.objects.create_user(username='buyer', password='testpass123')
        self.seller = User.objects.create_user(username='seller', password='testpass123')
        self.category = Category.objects.create(name='Livestock')
        self.item = Item.objects.create(
            name='Test Cow',
            description='A test cow',
            price=1000.00,
            category=self.category,
            created_by=self.seller
        )
        
    def test_order_creation(self):
        """Test order can be created."""
        order = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            item=self.item,
            item_price=Decimal('1000.00'),
            final_price=Decimal('1000.00')
        )
        
        self.assertEqual(order.status, 'pending_payment')
        self.assertIsNotNone(order.order_number)
        
    def test_order_number_unique(self):
        """Test order numbers are unique."""
        order1 = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            item=self.item,
            item_price=Decimal('1000.00'),
            final_price=Decimal('1000.00')
        )
        order2 = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            item=self.item,
            item_price=Decimal('1000.00'),
            final_price=Decimal('1000.00')
        )
        
        self.assertNotEqual(order1.order_number, order2.order_number)


class WishlistModelTest(TestCase):
    """Tests for Wishlist model."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        self.category = Category.objects.create(name='Livestock')
        self.item = Item.objects.create(
            name='Test Cow',
            description='A test cow',
            price=1000.00,
            category=self.category,
            created_by=self.user
        )
        
    def test_wishlist_creation(self):
        """Test wishlist item can be created."""
        wishlist_item = Wishlist.objects.create(
            user=self.user,
            item=self.item,
            price_when_added=self.item.price
        )
        
        self.assertEqual(wishlist_item.price_when_added, Decimal('1000.00'))


class OrderViewTest(TestCase):
    """Tests for Order views."""
    
    def setUp(self):
        self.client = Client()
        self.buyer = User.objects.create_user(username='buyer', password='testpass123')
        self.seller = User.objects.create_user(username='seller', password='testpass123')
        self.category = Category.objects.create(name='Livestock')
        self.item = Item.objects.create(
            name='Test Cow',
            description='A test cow',
            price=1000.00,
            category=self.category,
            created_by=self.seller,
            is_negotiable=True
        )
        
    def test_my_orders_requires_login(self):
        """My orders view requires authentication."""
        response = self.client.get(reverse('orders:my_orders'))
        self.assertEqual(response.status_code, 302)
        
    def test_my_orders_authenticated(self):
        """Authenticated user can access my orders."""
        self.client.login(username='buyer', password='testpass123')
        response = self.client.get(reverse('orders:my_orders'))
        self.assertEqual(response.status_code, 200)
        
    def test_wishlist_requires_login(self):
        """Wishlist view requires authentication."""
        response = self.client.get(reverse('orders:wishlist'))
        self.assertEqual(response.status_code, 302)
        
    def test_add_to_wishlist(self):
        """User can add item to wishlist."""
        self.client.login(username='buyer', password='testpass123')
        
        response = self.client.get(reverse('orders:add_wishlist', args=[self.item.pk]))
        
        self.assertEqual(Wishlist.objects.count(), 1)
        wishlist = Wishlist.objects.first()
        self.assertEqual(wishlist.user, self.buyer)
        self.assertEqual(wishlist.item, self.item)
