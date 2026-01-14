from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

app_name = 'farmer'

urlpatterns = [
    path('', views.index, name='index'),
    path('contact/', views.contact, name='contact'),
    path('signup/', views.signup, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='farmer/login.html', authentication_form=LoginForm), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # Profile
    path('profile/', views.my_profile, name='my_profile'),
    path('profile/followers/', views.my_followers, name='my_followers'),
    
    # Seller profiles
    path('seller/<str:username>/', views.seller_profile, name='seller_profile'),
    path('seller/<str:username>/reviews/', views.seller_reviews, name='seller_reviews'),
    path('seller/<str:username>/follow/', views.follow_seller, name='follow'),
    path('seller/<str:username>/unfollow/', views.unfollow_seller, name='unfollow'),
]