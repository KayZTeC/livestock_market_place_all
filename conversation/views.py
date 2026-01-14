from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Max, Count
from django.contrib import messages

from item.models import Item
from .models import Conversation, Message
from .forms import MessageForm, NewConversationForm


@login_required
def inbox(request):
    """View all conversations for the current user."""
    conversations = Conversation.objects.filter(
        members=request.user
    ).annotate(
        last_message_time=Max('messages__created_at'),
        unread_count=Count('messages', filter=Q(messages__is_read=False) & ~Q(messages__sender=request.user))
    ).order_by('-last_message_time')
    
    return render(request, 'conversation/inbox.html', {
        'conversations': conversations
    })


@login_required
def detail(request, pk):
    """View a specific conversation and send messages."""
    conversation = get_object_or_404(Conversation, pk=pk, members=request.user)
    
    # Mark unread messages as read
    conversation.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)
    
    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.conversation = conversation
            message.sender = request.user
            message.save()
            
            # Update conversation timestamp
            conversation.save()
            
            return redirect('conversation:detail', pk=pk)
    else:
        form = MessageForm()
    
    return render(request, 'conversation/detail.html', {
        'conversation': conversation,
        'form': form
    })


@login_required
def new_conversation(request, item_pk):
    """Start a new conversation about an item."""
    item = get_object_or_404(Item, pk=item_pk, is_active=True)
    
    # Can't message yourself
    if item.created_by == request.user:
        messages.error(request, "You can't send a message to yourself.")
        return redirect('item:detail', pk=item_pk)
    
    # Check if conversation already exists
    existing_conversation = Conversation.objects.filter(
        item=item,
        members=request.user
    ).filter(
        members=item.created_by
    ).first()
    
    if existing_conversation:
        return redirect('conversation:detail', pk=existing_conversation.pk)
    
    if request.method == 'POST':
        form = NewConversationForm(request.POST)
        if form.is_valid():
            # Create conversation
            conversation = Conversation.objects.create(item=item)
            conversation.members.add(request.user, item.created_by)
            
            # Create first message
            Message.objects.create(
                conversation=conversation,
                sender=request.user,
                content=form.cleaned_data['message']
            )
            
            messages.success(request, 'Message sent successfully!')
            return redirect('conversation:detail', pk=conversation.pk)
    else:
        form = NewConversationForm()
    
    return render(request, 'conversation/new.html', {
        'form': form,
        'item': item
    })


@login_required
def delete_conversation(request, pk):
    """Delete/leave a conversation."""
    conversation = get_object_or_404(Conversation, pk=pk, members=request.user)
    
    if request.method == 'POST':
        # Remove user from conversation
        conversation.members.remove(request.user)
        
        # If no members left, delete conversation
        if conversation.members.count() == 0:
            conversation.delete()
        
        messages.success(request, 'Conversation deleted.')
        return redirect('conversation:inbox')
    
    return render(request, 'conversation/delete_confirm.html', {
        'conversation': conversation
    })
