from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import Notification, NotificationPreference


@login_required
def notification_list(request):
    """View all notifications."""
    all_notifications = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    unread_count = all_notifications.filter(is_read=False).count()
    notifications = all_notifications[:50]
    
    return render(request, 'notifications/list.html', {
        'notifications': notifications,
        'unread_count': unread_count
    })


@login_required
def mark_read(request, pk):
    """Mark a notification as read."""
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notification.mark_as_read()
    
    # Redirect to linked content if available
    if notification.content_object:
        return redirect('notifications:list')
    
    return redirect('notifications:list')


@login_required
def mark_all_read(request):
    """Mark all notifications as read."""
    if request.method == 'POST':
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        messages.success(request, 'All notifications marked as read.')
    
    return redirect('notifications:list')


@login_required
def delete_notification(request, pk):
    """Delete a notification."""
    Notification.objects.filter(pk=pk, recipient=request.user).delete()
    messages.success(request, 'Notification deleted.')
    return redirect('notifications:list')


@login_required
def clear_all(request):
    """Clear all notifications."""
    if request.method == 'POST':
        Notification.objects.filter(recipient=request.user).delete()
        messages.success(request, 'All notifications cleared.')
    
    return redirect('notifications:list')


@login_required
def preferences(request):
    """Manage notification preferences."""
    prefs, created = NotificationPreference.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # Update preferences from form
        prefs.email_messages = 'email_messages' in request.POST
        prefs.email_offers = 'email_offers' in request.POST
        prefs.email_orders = 'email_orders' in request.POST
        prefs.email_reviews = 'email_reviews' in request.POST
        prefs.email_price_drops = 'email_price_drops' in request.POST
        prefs.email_new_listings = 'email_new_listings' in request.POST
        prefs.app_messages = 'app_messages' in request.POST
        prefs.app_offers = 'app_offers' in request.POST
        prefs.app_orders = 'app_orders' in request.POST
        prefs.app_reviews = 'app_reviews' in request.POST
        prefs.save()
        
        messages.success(request, 'Notification preferences updated.')
        return redirect('notifications:preferences')
    
    return render(request, 'notifications/preferences.html', {
        'prefs': prefs
    })
