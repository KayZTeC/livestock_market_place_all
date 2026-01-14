from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from .models import Profile


class ProfileModelTest(TestCase):
    """Tests for the Profile model."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testfarmer',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_profile_created_on_user_creation(self):
        """Profile should be auto-created when user is created."""
        self.assertTrue(hasattr(self.user, 'profile'))
        self.assertIsInstance(self.user.profile, Profile)
    
    def test_profile_str(self):
        """Test profile string representation."""
        self.assertEqual(str(self.user.profile), "testfarmer's profile")
    
    def test_full_address(self):
        """Test full_address property."""
        profile = self.user.profile
        profile.address = '123 Farm Road'
        profile.city = 'Farmville'
        profile.state = 'TX'
        profile.country = 'USA'
        profile.save()
        
        self.assertEqual(profile.full_address, '123 Farm Road, Farmville, TX, USA')
    
    def test_full_address_partial(self):
        """Test full_address with partial data."""
        profile = self.user.profile
        profile.city = 'Austin'
        profile.state = 'TX'
        profile.save()
        
        self.assertEqual(profile.full_address, 'Austin, TX, USA')


class SignupViewTest(TestCase):
    """Tests for signup functionality."""
    
    def setUp(self):
        self.client = Client()
    
    def test_signup_page_loads(self):
        """Signup page should load successfully."""
        response = self.client.get(reverse('farmer:signup'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'farmer/signup.html')
    
    def test_signup_success(self):
        """User should be able to signup with valid data."""
        response = self.client.post(reverse('farmer:signup'), {
            'username': 'newfarmer',
            'email': 'newfarmer@example.com',
            'password1': 'complexpassword123',
            'password2': 'complexpassword123',
        })
        self.assertEqual(response.status_code, 302)  # Redirect on success
        self.assertTrue(User.objects.filter(username='newfarmer').exists())


class IndexViewTest(TestCase):
    """Tests for the index view."""
    
    def setUp(self):
        self.client = Client()
    
    def test_index_page_loads(self):
        """Index page should load successfully."""
        response = self.client.get(reverse('farmer:index'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'farmer/index.html')


class ContactViewTest(TestCase):
    """Tests for the contact view."""
    
    def setUp(self):
        self.client = Client()
    
    def test_contact_page_loads(self):
        """Contact page should load successfully."""
        response = self.client.get(reverse('farmer:contact'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'farmer/contact.html')
