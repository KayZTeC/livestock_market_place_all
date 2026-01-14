from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from decimal import Decimal

from item.models import Category, Item


class DashboardViewTest(TestCase):
    """Tests for the dashboard view."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testfarmer',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Cattle')
    
    def test_dashboard_requires_login(self):
        """Dashboard should require authentication."""
        response = self.client.get(reverse('dashboard:index'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)
    
    def test_dashboard_authenticated(self):
        """Authenticated user can access dashboard."""
        self.client.login(username='testfarmer', password='testpass123')
        response = self.client.get(reverse('dashboard:index'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'dashboard/index.html')
    
    def test_dashboard_shows_only_own_items(self):
        """Dashboard should only show user's own items."""
        # Create item for test user
        Item.objects.create(
            category=self.category,
            name='My Item',
            price=Decimal('100.00'),
            created_by=self.user
        )
        
        # Create item for another user
        other_user = User.objects.create_user(username='other', password='pass123')
        Item.objects.create(
            category=self.category,
            name='Other Item',
            price=Decimal('200.00'),
            created_by=other_user
        )
        
        self.client.login(username='testfarmer', password='testpass123')
        response = self.client.get(reverse('dashboard:index'))
        
        self.assertContains(response, 'My Item')
        self.assertNotContains(response, 'Other Item')
    
    def test_dashboard_excludes_soft_deleted(self):
        """Dashboard should not show soft-deleted items."""
        item = Item.objects.create(
            category=self.category,
            name='Deleted Item',
            price=Decimal('100.00'),
            created_by=self.user
        )
        item.soft_delete()
        
        self.client.login(username='testfarmer', password='testpass123')
        response = self.client.get(reverse('dashboard:index'))
        
        self.assertNotContains(response, 'Deleted Item')


class DashboardPaginationTest(TestCase):
    """Tests for dashboard pagination."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='farmer', password='pass123')
        self.category = Category.objects.create(name='Cattle')
        
        # Create 15 items
        for i in range(15):
            Item.objects.create(
                category=self.category,
                name=f'Item {i}',
                price=Decimal('100.00'),
                created_by=self.user
            )
    
    def test_pagination(self):
        """Dashboard should paginate items."""
        self.client.login(username='farmer', password='pass123')
        response = self.client.get(reverse('dashboard:index'))
        
        self.assertEqual(len(response.context['items']), 10)  # ITEMS_PER_PAGE
