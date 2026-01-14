from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

from .models import Notification, NotificationPreference


class NotificationModelTest(TestCase):
    """Tests for Notification model."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        # Delete auto-created notification preferences for testing
        NotificationPreference.objects.filter(user=self.user).delete()
        
    def test_notification_creation(self):
        """Test notification can be created."""
        notification = Notification.objects.create(
            recipient=self.user,
            notification_type='message',
            title='New message',
            message='You have a new message from seller.'
        )
        
        self.assertFalse(notification.is_read)
        self.assertEqual(notification.notification_type, 'message')
        
    def test_notification_preference_creation(self):
        """Test notification preferences can be created."""
        prefs = NotificationPreference.objects.create(user=self.user)
        
        # Check defaults
        self.assertTrue(prefs.email_messages)
        self.assertTrue(prefs.email_offers)
        self.assertTrue(prefs.app_messages)


class NotificationViewTest(TestCase):
    """Tests for Notification views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        
    def test_notification_list_requires_login(self):
        """Notification list requires authentication."""
        response = self.client.get(reverse('notifications:list'))
        self.assertEqual(response.status_code, 302)
        
    def test_notification_list_authenticated(self):
        """Authenticated user can access notification list."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('notifications:list'))
        self.assertEqual(response.status_code, 200)
        
    def test_mark_all_read(self):
        """Mark all notifications as read."""
        self.client.login(username='testuser', password='testpass123')
        
        # Create unread notifications
        for i in range(3):
            Notification.objects.create(
                recipient=self.user,
                notification_type='message',
                title=f'Test {i}',
                message='Test message'
            )
        
        self.assertEqual(Notification.objects.filter(is_read=False).count(), 3)
        
        response = self.client.post(reverse('notifications:mark_all_read'))
        
        self.assertEqual(Notification.objects.filter(is_read=False).count(), 0)
