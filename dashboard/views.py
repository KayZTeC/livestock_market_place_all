from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

from item.models import Item

ITEMS_PER_PAGE = 10


@login_required
def index(request):
    items_list = Item.objects.filter(
        created_by=request.user, 
        is_active=True
    ).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(items_list, ITEMS_PER_PAGE)
    page = request.GET.get('page', 1)
    
    try:
        items = paginator.page(page)
    except PageNotAnInteger:
        items = paginator.page(1)
    except EmptyPage:
        items = paginator.page(paginator.num_pages)
    
    return render(request, 'dashboard/index.html', {
        'items': items
    })