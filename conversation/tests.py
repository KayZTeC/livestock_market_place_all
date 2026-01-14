from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse

from item.models import Category, Item
from .models import Conversation, Message


class ConversationModelTest(TestCase):
    """Tests for Conversation model."""
    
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
        
    def test_conversation_creation(self):
        """Test conversation can be created."""
        conversation = Conversation.objects.create(item=self.item)
        conversation.members.add(self.buyer, self.seller)
        
        self.assertEqual(conversation.members.count(), 2)
        self.assertEqual(conversation.item, self.item)
        
    def test_message_creation(self):
        """Test message can be created."""
        conversation = Conversation.objects.create(item=self.item)
        conversation.members.add(self.buyer, self.seller)
        
        message = Message.objects.create(
            conversation=conversation,
            sender=self.buyer,
            content='Is this still available?'
        )
        
        self.assertEqual(message.sender, self.buyer)
        self.assertFalse(message.is_read)


class ConversationViewTest(TestCase):
    """Tests for Conversation views."""
    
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
            created_by=self.seller
        )
        
    def test_inbox_requires_login(self):
        """Inbox should require authentication."""
        response = self.client.get(reverse('conversation:inbox'))
        self.assertEqual(response.status_code, 302)
        
    def test_inbox_authenticated(self):
        """Authenticated user can access inbox."""
        self.client.login(username='buyer', password='testpass123')
        response = self.client.get(reverse('conversation:inbox'))
        self.assertEqual(response.status_code, 200)
        
    def test_new_conversation_creates_conversation(self):
        """New conversation view creates conversation."""
        self.client.login(username='buyer', password='testpass123')
        
        response = self.client.post(
            reverse('conversation:new', args=[self.item.pk]),
            {'message': 'Is this still available?'}
        )
        
        self.assertEqual(Conversation.objects.count(), 1)
        conversation = Conversation.objects.first()
        self.assertEqual(conversation.item, self.item)
        self.assertIn(self.buyer, conversation.members.all())
        self.assertIn(self.seller, conversation.members.all())
        
    def test_cannot_message_own_item(self):
        """Seller cannot start conversation on own item."""
        self.client.login(username='seller', password='testpass123')
        
        response = self.client.get(reverse('conversation:new', args=[self.item.pk]))
        self.assertEqual(response.status_code, 302)  # Redirected
