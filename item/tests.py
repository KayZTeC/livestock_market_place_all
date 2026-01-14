from decimal import Decimal

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile

from .models import Category, Item


class CategoryModelTest(TestCase):
    """Tests for the Category model."""
    
    def setUp(self):
        self.category = Category.objects.create(name='Cattle')
    
    def test_category_str(self):
        """Test category string representation."""
        self.assertEqual(str(self.category), 'Cattle')
    
    def test_category_ordering(self):
        """Categories should be ordered by name."""
        Category.objects.create(name='Sheep')
        Category.objects.create(name='Goats')
        
        categories = list(Category.objects.values_list('name', flat=True))
        self.assertEqual(categories, ['Cattle', 'Goats', 'Sheep'])


class ItemModelTest(TestCase):
    """Tests for the Item model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testfarmer',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Cattle')
        self.item = Item.objects.create(
            category=self.category,
            name='Angus Bull',
            description='High quality breeding bull',
            price=Decimal('5000.00'),
            created_by=self.user
        )
    
    def test_item_str(self):
        """Test item string representation."""
        self.assertEqual(str(self.item), 'Angus Bull')
    
    def test_item_default_values(self):
        """Test default values are set correctly."""
        self.assertFalse(self.item.is_sold)
        self.assertTrue(self.item.is_active)
    
    def test_soft_delete(self):
        """Test soft delete functionality."""
        self.item.soft_delete()
        self.item.refresh_from_db()
        self.assertFalse(self.item.is_active)
    
    def test_restore(self):
        """Test restore functionality."""
        self.item.is_active = False
        self.item.save()
        
        self.item.restore()
        self.item.refresh_from_db()
        self.assertTrue(self.item.is_active)


class ItemViewsTest(TestCase):
    """Tests for item views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testfarmer',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Cattle')
        self.item = Item.objects.create(
            category=self.category,
            name='Test Bull',
            price=Decimal('3000.00'),
            created_by=self.user
        )
    
    def test_items_list_view(self):
        """Items list page should load successfully."""
        response = self.client.get(reverse('item:items'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'item/items.html')
    
    def test_items_list_excludes_sold(self):
        """Sold items should not appear in list."""
        self.item.is_sold = True
        self.item.save()
        
        response = self.client.get(reverse('item:items'))
        self.assertNotContains(response, 'Test Bull')
    
    def test_items_list_excludes_deleted(self):
        """Soft-deleted items should not appear in list."""
        self.item.soft_delete()
        
        response = self.client.get(reverse('item:items'))
        self.assertNotContains(response, 'Test Bull')
    
    def test_item_detail_view(self):
        """Item detail page should load successfully."""
        response = self.client.get(reverse('item:detail', args=[self.item.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'item/detail.html')
    
    def test_item_detail_404_for_deleted(self):
        """Soft-deleted item should return 404."""
        self.item.soft_delete()
        
        response = self.client.get(reverse('item:detail', args=[self.item.pk]))
        self.assertEqual(response.status_code, 404)
    
    def test_new_item_requires_login(self):
        """New item view requires authentication."""
        response = self.client.get(reverse('item:new'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)
    
    def test_new_item_authenticated(self):
        """Authenticated user can access new item form."""
        self.client.login(username='testfarmer', password='testpass123')
        response = self.client.get(reverse('item:new'))
        self.assertEqual(response.status_code, 200)
    
    def test_edit_item_requires_login(self):
        """Edit view requires authentication."""
        response = self.client.get(reverse('item:edit', args=[self.item.pk]))
        self.assertEqual(response.status_code, 302)
    
    def test_delete_requires_post(self):
        """Delete should only work with POST method."""
        self.client.login(username='testfarmer', password='testpass123')
        response = self.client.get(reverse('item:delete', args=[self.item.pk]))
        
        # Should redirect without deleting
        self.item.refresh_from_db()
        self.assertTrue(self.item.is_active)
    
    def test_delete_soft_deletes_item(self):
        """Delete should soft-delete the item."""
        self.client.login(username='testfarmer', password='testpass123')
        response = self.client.post(reverse('item:delete', args=[self.item.pk]))
        
        self.item.refresh_from_db()
        self.assertFalse(self.item.is_active)
    
    def test_search_items(self):
        """Search should filter items by query."""
        response = self.client.get(reverse('item:items'), {'query': 'Bull'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Bull')
    
    def test_filter_by_category(self):
        """Should filter items by category."""
        response = self.client.get(reverse('item:items'), {'category_id': self.category.pk})
        self.assertEqual(response.status_code, 200)


class ItemPaginationTest(TestCase):
    """Tests for pagination."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='farmer', password='pass123')
        self.category = Category.objects.create(name='Cattle')
        
        # Create 15 items to test pagination
        for i in range(15):
            Item.objects.create(
                category=self.category,
                name=f'Item {i}',
                price=Decimal('100.00'),
                created_by=self.user
            )
    
    def test_pagination_first_page(self):
        """First page should have correct number of items."""
        response = self.client.get(reverse('item:items'))
        self.assertEqual(len(response.context['items']), 12)  # ITEMS_PER_PAGE
    
    def test_pagination_second_page(self):
        """Second page should have remaining items."""
        response = self.client.get(reverse('item:items'), {'page': 2})
        self.assertEqual(len(response.context['items']), 3)
