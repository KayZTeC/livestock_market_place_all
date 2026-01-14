from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Profile


class LoginForm(AuthenticationForm):
    
    username = forms.CharField(widget=forms.TextInput(attrs={
        'placeholder': 'Your username', 
        'class': 'w-full py-4 px-6 rounded-xl'
    }))
    
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'placeholder': 'Your password', 
        'class': 'w-full py-4 px-6 rounded-xl'
    }))

class SignupForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
    
    username = forms.CharField(widget=forms.TextInput(attrs={
        'placeholder': 'Your username', 
        'class': 'w-full py-4 px-6 rounded-xl'
    }))
    
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'placeholder': 'Your email address', 
        'class': 'w-full py-4 px-6 rounded-xl'
    }))
    password1 = forms.CharField(widget=forms.PasswordInput(attrs={
        'placeholder': 'Your password', 
        'class': 'w-full py-4 px-6 rounded-xl'
    }))
    
    password2 = forms.CharField(widget=forms.PasswordInput(attrs={
        'placeholder': 'Confirm your password',
        'class': 'w-full py-4 px-6 rounded-xl'
    }))


class ProfileForm(forms.ModelForm):
    """Form for editing user profile."""
    
    class Meta:
        model = Profile
        fields = [
            'phone', 'address', 'city', 'state', 'country', 'zip_code',
            'bio', 'avatar', 'business_name', 'website'
        ]
        widgets = {
            'phone': forms.TextInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'placeholder': 'Phone number'
            }),
            'address': forms.Textarea(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'rows': 2,
                'placeholder': 'Street address'
            }),
            'city': forms.TextInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'placeholder': 'City'
            }),
            'state': forms.TextInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'placeholder': 'State/Province'
            }),
            'country': forms.TextInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'placeholder': 'Country'
            }),
            'zip_code': forms.TextInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'placeholder': 'ZIP/Postal code'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'rows': 4,
                'placeholder': 'Tell buyers about yourself...'
            }),
            'business_name': forms.TextInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'placeholder': 'Business/Farm name'
            }),
            'website': forms.URLInput(attrs={
                'class': 'w-full py-4 px-6 rounded-xl border',
                'placeholder': 'https://yourwebsite.com'
            }),
        }