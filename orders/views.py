from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator

from item.models import Item
from farmer.models import Profile, Review
from .models import Offer, Order, Wishlist, SavedSearch
from .forms import OfferForm, CounterOfferForm, ReviewForm, SavedSearchForm


# ============== OFFER VIEWS ==============

@login_required
def make_offer(request, item_pk):
    """Make an offer on an item."""
    item = get_object_or_404(Item, pk=item_pk, is_active=True, status='available')
    
    # Can't make offer on own item
    if item.created_by == request.user:
        messages.error(request, "You can't make an offer on your own item.")
        return redirect('item:detail', pk=item_pk)
    
    # Check if user already has a pending offer
    existing_offer = Offer.objects.filter(
        item=item,
        buyer=request.user,
        status__in=['pending', 'countered']
    ).first()
    
    if existing_offer:
        messages.info(request, 'You already have a pending offer on this item.')
        return redirect('orders:offer_detail', pk=existing_offer.pk)
    
    if request.method == 'POST':
        form = OfferForm(request.POST)
        if form.is_valid():
            offer = form.save(commit=False)
            offer.item = item
            offer.buyer = request.user
            offer.seller = item.created_by
            offer.save()
            
            messages.success(request, 'Your offer has been sent!')
            return redirect('orders:my_offers')
    else:
        form = OfferForm()
    
    return render(request, 'orders/make_offer.html', {
        'form': form,
        'item': item
    })


@login_required
def my_offers(request):
    """View all offers made by the current user."""
    offers_made = Offer.objects.filter(buyer=request.user).order_by('-created_at')
    offers_received = Offer.objects.filter(seller=request.user).order_by('-created_at')
    
    return render(request, 'orders/my_offers.html', {
        'offers_made': offers_made,
        'offers_received': offers_received
    })


@login_required
def offer_detail(request, pk):
    """View offer details."""
    offer = get_object_or_404(
        Offer.objects.select_related('item', 'buyer', 'seller'),
        pk=pk
    )
    
    # Check permission
    if request.user not in [offer.buyer, offer.seller]:
        messages.error(request, "You don't have permission to view this offer.")
        return redirect('item:items')
    
    return render(request, 'orders/offer_detail.html', {
        'offer': offer
    })


@login_required
def respond_to_offer(request, pk):
    """Accept, reject, or counter an offer."""
    offer = get_object_or_404(Offer, pk=pk, seller=request.user, status__in=['pending', 'countered'])
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'accept':
            offer.status = 'accepted'
            offer.save()
            
            # Create order
            Order.objects.create(
                buyer=offer.buyer,
                seller=offer.seller,
                item=offer.item,
                offer=offer,
                total_amount=offer.counter_amount or offer.amount
            )
            
            # Mark item as sold
            offer.item.status = 'sold'
            offer.item.is_active = False
            offer.item.save()
            
            messages.success(request, 'Offer accepted! Order has been created.')
            
        elif action == 'reject':
            offer.status = 'rejected'
            offer.save()
            messages.info(request, 'Offer rejected.')
            
        elif action == 'counter':
            form = CounterOfferForm(request.POST, instance=offer)
            if form.is_valid():
                offer = form.save(commit=False)
                offer.status = 'countered'
                offer.save()
                messages.success(request, 'Counter offer sent!')
        
        return redirect('orders:my_offers')
    
    form = CounterOfferForm()
    return render(request, 'orders/respond_offer.html', {
        'offer': offer,
        'form': form
    })


@login_required
def accept_counter_offer(request, pk):
    """Accept a counter offer (as buyer)."""
    offer = get_object_or_404(Offer, pk=pk, buyer=request.user, status='countered')
    
    if request.method == 'POST':
        offer.status = 'accepted'
        offer.save()
        
        # Create order
        Order.objects.create(
            buyer=offer.buyer,
            seller=offer.seller,
            item=offer.item,
            offer=offer,
            total_amount=offer.counter_amount or offer.amount
        )
        
        # Mark item as sold
        offer.item.status = 'sold'
        offer.item.is_active = False
        offer.item.save()
        
        messages.success(request, 'Counter offer accepted! Order has been created.')
        return redirect('orders:my_orders')
    
    return redirect('orders:offer_detail', pk=pk)


# ============== ORDER VIEWS ==============

@login_required
def my_orders(request):
    """View all orders (purchases and sales)."""
    purchases = Order.objects.filter(buyer=request.user).order_by('-created_at')
    sales = Order.objects.filter(seller=request.user).order_by('-created_at')
    
    return render(request, 'orders/my_orders.html', {
        'purchases': purchases,
        'sales': sales
    })


@login_required
def order_detail(request, pk):
    """View order details."""
    order = get_object_or_404(
        Order.objects.select_related('item', 'buyer', 'seller', 'offer'),
        pk=pk
    )
    
    # Check permission
    if request.user not in [order.buyer, order.seller]:
        messages.error(request, "You don't have permission to view this order.")
        return redirect('item:items')
    
    return render(request, 'orders/order_detail.html', {
        'order': order
    })


@login_required
def update_order_status(request, pk):
    """Update order status (seller only)."""
    order = get_object_or_404(Order, pk=pk, seller=request.user)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid_statuses = ['confirmed', 'shipped', 'delivered', 'cancelled']
        
        if new_status in valid_statuses:
            order.status = new_status
            order.save()
            messages.success(request, f'Order status updated to {new_status}.')
    
    return redirect('orders:order_detail', pk=pk)


# ============== WISHLIST VIEWS ==============

@login_required
def wishlist(request):
    """View user's wishlist."""
    items = Wishlist.objects.filter(user=request.user).select_related('item')
    return render(request, 'orders/wishlist.html', {
        'wishlist_items': items
    })


@login_required
def add_to_wishlist(request, item_pk):
    """Add item to wishlist."""
    item = get_object_or_404(Item, pk=item_pk, is_active=True)
    
    wishlist_item, created = Wishlist.objects.get_or_create(
        user=request.user,
        item=item,
        defaults={'price_when_added': item.price}
    )
    
    if created:
        messages.success(request, f'{item.name} added to your wishlist.')
    else:
        messages.info(request, f'{item.name} is already in your wishlist.')
    
    return redirect('item:detail', pk=item_pk)


@login_required
def remove_from_wishlist(request, item_pk):
    """Remove item from wishlist."""
    Wishlist.objects.filter(user=request.user, item_id=item_pk).delete()
    messages.success(request, 'Item removed from wishlist.')
    
    next_url = request.GET.get('next', 'orders:wishlist')
    return redirect(next_url)


# ============== SAVED SEARCH VIEWS ==============

@login_required
def saved_searches(request):
    """View saved searches."""
    searches = SavedSearch.objects.filter(user=request.user)
    return render(request, 'orders/saved_searches.html', {
        'searches': searches
    })


@login_required
def save_search(request):
    """Save current search criteria."""
    if request.method == 'POST':
        form = SavedSearchForm(request.POST)
        if form.is_valid():
            SavedSearch.objects.create(
                user=request.user,
                name=form.cleaned_data['name'],
                query=request.GET.get('query', ''),
                category_id=request.GET.get('category'),
                min_price=request.GET.get('min_price'),
                max_price=request.GET.get('max_price'),
                email_alerts=form.cleaned_data['email_alerts']
            )
            messages.success(request, 'Search saved!')
            return redirect('orders:saved_searches')
    else:
        form = SavedSearchForm()
    
    return render(request, 'orders/save_search.html', {
        'form': form
    })


@login_required
def delete_saved_search(request, pk):
    """Delete a saved search."""
    SavedSearch.objects.filter(pk=pk, user=request.user).delete()
    messages.success(request, 'Saved search deleted.')
    return redirect('orders:saved_searches')


# ============== REVIEW VIEWS ==============

@login_required
def leave_review(request, order_pk):
    """Leave a review for a completed order."""
    order = get_object_or_404(Order, pk=order_pk, buyer=request.user, status='delivered')
    
    # Check if review already exists
    existing_review = Review.objects.filter(
        reviewer=request.user,
        seller=order.seller,
        order=order
    ).first()
    
    if existing_review:
        messages.info(request, 'You have already reviewed this order.')
        return redirect('orders:order_detail', pk=order_pk)
    
    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.reviewer = request.user
            review.seller = order.seller
            review.order = order
            review.save()
            
            messages.success(request, 'Thank you for your review!')
            return redirect('orders:order_detail', pk=order_pk)
    else:
        form = ReviewForm()
    
    return render(request, 'orders/leave_review.html', {
        'form': form,
        'order': order
    })
