from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Count, Avg
from .models import Category, Product
from reviews.models import Review

def home_view(request):
    categories = Category.objects.annotate(prod_count=Count('products')).filter(prod_count__gt=0)[:8]
    if not categories.exists():
        categories = Category.objects.all()[:8]

    featured_products = Product.objects.filter(is_active=True, is_featured=True)[:8]
    latest_products = Product.objects.filter(is_active=True).order_by('-created_at')[:8]
    best_selling_products = Product.objects.filter(is_active=True).order_by('stock')[:8]

    recent_reviews = Review.objects.select_related('user', 'product').order_by('-created_at')[:6]

    context = {
        'categories': categories,
        'featured_products': featured_products,
        'latest_products': latest_products,
        'best_selling_products': best_selling_products,
        'recent_reviews': recent_reviews,
    }
    return render(request, 'home.html', context)


def product_list_view(request):
    products = Product.objects.filter(is_active=True)
    categories = Category.objects.all()

    query = request.GET.get('q', '').strip()
    selected_category = request.GET.get('category', '').strip()
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    rating_filter = request.GET.get('rating', '')
    sort_by = request.GET.get('sort', 'newest')

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(brand__icontains=query) |
            Q(category__name__icontains=query) |
            Q(description__icontains=query)
        )

    if selected_category:
        products = products.filter(category__slug=selected_category)

    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except ValueError:
            pass

    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except ValueError:
            pass

    if rating_filter:
        try:
            target_rating = float(rating_filter)
            products = products.annotate(avg_r=Avg('reviews__rating')).filter(avg_r__gte=target_rating)
        except ValueError:
            pass

    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'popular':
        products = products.annotate(rev_count=Count('reviews')).order_by('-rev_count')
    else:
        products = products.order_by('-created_at')

    context = {
        'products': products,
        'categories': categories,
        'query': query,
        'selected_category': selected_category,
        'min_price': min_price,
        'max_price': max_price,
        'rating_filter': rating_filter,
        'sort_by': sort_by,
        'total_count': products.count(),
    }
    return render(request, 'products/shop.html', context)


def product_detail_view(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    related_products = Product.objects.filter(category=product.category, is_active=True).exclude(pk=product.pk)[:4]
    reviews = product.reviews.select_related('user').all()

    user_has_purchased = False
    if request.user.is_authenticated:
        user_has_purchased = request.user.orders.filter(items__product=product).exists()

    context = {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
        'user_has_purchased': user_has_purchased,
    }
    return render(request, 'products/detail.html', context)
