from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.cache import cache
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Count, Avg

from item.models import Item, Category

from .forms import SignupForm, ProfileForm
from .models import Profile, Follow, Review

ITEMS_PER_PAGE = 10


def get_cached_categories():
    """Get categories from cache or database."""
    cache_key = 'all_categories'
    categories = cache.get(cache_key)
    if categories is None:
        categories = list(Category.objects.all())
        cache_timeout = getattr(settings, 'CATEGORY_CACHE_TIMEOUT', 3600)
        cache.set(cache_key, categories, cache_timeout)
    return categories


def index(request):
    items_list = Item.objects.filter(is_sold=False, is_active=True)[:10]
    categories = get_cached_categories()
    
    return render(request, 'farmer/index.html', {
        'categories': categories,
        'items': items_list,
    })
    
def contact(request):
    return render(request, 'farmer/contact.html')

def signup(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            form.save()
            
            return redirect('/login/') 
    else:
      form = SignupForm()
    
    return render(request, 'farmer/signup.html', {
        'form': form,
    })


# ============== SELLER PROFILE VIEWS ==============

def seller_profile(request, username):
    """Public seller profile page."""
    seller = get_object_or_404(User, username=username)
    profile = seller.profile
    
    # Get seller's listings
    items = Item.objects.filter(
        created_by=seller, 
        is_active=True
    ).order_by('-created_at')[:12]
    
    # Get reviews
    reviews = Review.objects.filter(seller=seller).select_related('reviewer')[:10]
    
    # Check if current user is following
    is_following = False
    if request.user.is_authenticated:
        is_following = Follow.objects.filter(
            follower=request.user, 
            following=seller
        ).exists()
    
    # Stats
    total_items = Item.objects.filter(created_by=seller).count()
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg']
    
    return render(request, 'farmer/seller_profile.html', {
        'seller': seller,
        'profile': profile,
        'items': items,
        'reviews': reviews,
        'is_following': is_following,
        'total_items': total_items,
        'avg_rating': round(avg_rating, 1) if avg_rating else None,
    })


@login_required
def follow_seller(request, username):
    """Follow a seller."""
    seller = get_object_or_404(User, username=username)
    
    if seller == request.user:
        messages.error(request, "You can't follow yourself.")
        return redirect('farmer:seller_profile', username=username)
    
    follow, created = Follow.objects.get_or_create(
        follower=request.user,
        following=seller
    )
    
    if created:
        messages.success(request, f'You are now following {seller.username}.')
    else:
        messages.info(request, f'You are already following {seller.username}.')
    
    return redirect('farmer:seller_profile', username=username)


@login_required
def unfollow_seller(request, username):
    """Unfollow a seller."""
    seller = get_object_or_404(User, username=username)
    
    Follow.objects.filter(follower=request.user, following=seller).delete()
    messages.success(request, f'You have unfollowed {seller.username}.')
    
    return redirect('farmer:seller_profile', username=username)


@login_required
def my_profile(request):
    """View and edit own profile."""
    profile = request.user.profile
    
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('farmer:my_profile')
    else:
        form = ProfileForm(instance=profile)
    
    # Get user stats
    my_items = Item.objects.filter(created_by=request.user)
    reviews = Review.objects.filter(seller=request.user)
    
    return render(request, 'farmer/my_profile.html', {
        'form': form,
        'profile': profile,
        'total_listings': my_items.count(),
        'active_listings': my_items.filter(is_active=True).count(),
        'total_reviews': reviews.count(),
        'avg_rating': reviews.aggregate(Avg('rating'))['rating__avg'],
        'follower_count': request.user.followers.count(),
        'following_count': request.user.following.count(),
    })


@login_required
def my_followers(request):
    """View followers and following."""
    followers = Follow.objects.filter(following=request.user).select_related('follower')
    following = Follow.objects.filter(follower=request.user).select_related('following')
    
    return render(request, 'farmer/followers.html', {
        'followers': followers,
        'following': following,
    })


def seller_reviews(request, username):
    """View all reviews for a seller."""
    seller = get_object_or_404(User, username=username)
    reviews = Review.objects.filter(seller=seller).select_related('reviewer', 'order')
    
    # Pagination
    paginator = Paginator(reviews, 20)
    page = request.GET.get('page')
    try:
        reviews = paginator.page(page)
    except PageNotAnInteger:
        reviews = paginator.page(1)
    except EmptyPage:
        reviews = paginator.page(paginator.num_pages)
    
    return render(request, 'farmer/seller_reviews.html', {
        'seller': seller,
        'reviews': reviews,
    })
