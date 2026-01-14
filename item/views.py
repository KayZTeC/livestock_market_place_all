from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.cache import cache
from django.conf import settings

from .forms import NewItemForm, EditItemForm
from .models import Category, Item

ITEMS_PER_PAGE = 12


def get_cached_categories():
    """Get categories from cache or database."""
    cache_key = 'all_categories'
    categories = cache.get(cache_key)
    if categories is None:
        categories = list(Category.objects.all())
        cache_timeout = getattr(settings, 'CATEGORY_CACHE_TIMEOUT', 3600)
        cache.set(cache_key, categories, cache_timeout)
    return categories


def items(request):
    query = request.GET.get('query', '')
    category_id = request.GET.get('category_id', 0)
    categories = get_cached_categories()
    items_list = Item.objects.filter(is_sold=False, is_active=True)
    
    if category_id:
        items_list = items_list.filter(category_id=category_id)
    
    if query:
        items_list = items_list.filter(Q(name__icontains=query) | Q(description__icontains=query))
    
    # Pagination
    paginator = Paginator(items_list, ITEMS_PER_PAGE)
    page = request.GET.get('page', 1)
    
    try:
        items = paginator.page(page)
    except PageNotAnInteger:
        items = paginator.page(1)
    except EmptyPage:
        items = paginator.page(paginator.num_pages)
    
    return render(request, 'item/items.html', {
        'items': items,
        'query': query,
        'categories': categories,
        'category_id': int(category_id) if category_id else 0,
    })

def detail(request, pk):
    item = get_object_or_404(Item, pk=pk, is_active=True)
    
    related_items = Item.objects.filter(
        category=item.category, 
        is_sold=False, 
        is_active=True
    ).exclude(pk=pk)[:3]
      
    return render(request, 'item/detail.html', {
        'item': item,
        'related_items': related_items
    })

@login_required
def new(request):
    if request.method == 'POST':
        
        form = NewItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.created_by = request.user
            item.save()
            
            return redirect('item:detail', pk=item.pk)
        
    else:
     
        form = NewItemForm()
    
    return render(request, 'item/form.html', {
        'form': form,
        'title': 'New item'
    })

@login_required
def edit(request, pk):
    item = get_object_or_404(Item, pk=pk, created_by=request.user)
    
    if request.method == 'POST':
        form = EditItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            
            return redirect('item:detail', pk=item.id)
    else:
        form = EditItemForm(instance=item)
    
    return render(request, 'item/form.html', {
        'form': form,
        'title': 'Edit item'
    })
    
@login_required
def delete(request, pk):
    item = get_object_or_404(Item, pk=pk, created_by=request.user, is_active=True)
    
    if request.method == 'POST':
        item.soft_delete()  # Soft delete instead of hard delete
        return redirect('dashboard:index')
    
    return redirect('item:detail', pk=pk)