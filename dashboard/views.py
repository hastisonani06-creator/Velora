from django.shortcuts import render, redirect, get_object_or_404
from accounts.decorators import admin_required
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils.text import slugify
from products.models import Product, Category, ProductImage
from orders.models import Order, OrderItem
from accounts.models import CustomUser
from reviews.models import Review

@admin_required
def dashboard_home(request):
    total_products = Product.objects.count()
    total_customers = CustomUser.objects.filter(is_staff=False).count()
    total_orders = Order.objects.count()
    
    total_sales = Order.objects.filter(payment_status='Paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00
    if total_sales == 0.00:
        total_sales = Order.objects.exclude(order_status='Cancelled').aggregate(Sum('total_amount'))['total_amount__sum'] or 0.00

    pending_orders = Order.objects.filter(order_status='Pending').count()
    delivered_orders = Order.objects.filter(order_status='Delivered').count()
    low_stock_products = Product.objects.filter(stock__lt=10, is_active=True).count()

    recent_orders = Order.objects.order_by('-created_at')[:8]
    low_stock_list = Product.objects.filter(stock__lt=10, is_active=True)[:5]

    # Chart data: order status distribution
    status_counts = {
        'Pending': Order.objects.filter(order_status='Pending').count(),
        'Confirmed': Order.objects.filter(order_status='Confirmed').count(),
        'Packed': Order.objects.filter(order_status='Packed').count(),
        'Shipped': Order.objects.filter(order_status='Shipped').count(),
        'Out for Delivery': Order.objects.filter(order_status='Out for Delivery').count(),
        'Delivered': Order.objects.filter(order_status='Delivered').count(),
        'Cancelled': Order.objects.filter(order_status='Cancelled').count(),
    }

    context = {
        'total_products': total_products,
        'total_customers': total_customers,
        'total_orders': total_orders,
        'total_sales': total_sales,
        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'low_stock_products': low_stock_products,
        'recent_orders': recent_orders,
        'low_stock_list': low_stock_list,
        'status_counts': status_counts,
    }
    return render(request, 'dashboard/index.html', context)


# Product Management
@admin_required
def admin_product_list(request):
    query = request.GET.get('q', '')
    products = Product.objects.all().select_related('category')
    if query:
        products = products.filter(Q(name__icontains=query) | Q(brand__icontains=query))
    return render(request, 'dashboard/products.html', {'products': products, 'query': query})


@admin_required
def admin_product_add(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        category_id = request.POST.get('category_id')
        brand = request.POST.get('brand', '').strip()
        description = request.POST.get('description', '').strip()
        price = request.POST.get('price')
        discount_price = request.POST.get('discount_price') or None
        stock = request.POST.get('stock', 0)
        sizes = request.POST.get('sizes', '').strip()
        colors = request.POST.get('colors', '').strip()
        is_featured = request.POST.get('is_featured') == 'on'
        is_active = request.POST.get('is_active') == 'on'
        main_image = request.FILES.get('main_image')

        category = get_object_or_404(Category, id=category_id)

        product = Product.objects.create(
            name=name,
            category=category,
            brand=brand,
            description=description,
            price=price,
            discount_price=discount_price,
            stock=stock,
            sizes=sizes,
            colors=colors,
            is_featured=is_featured,
            is_active=is_active,
            main_image=main_image
        )

        # Handle multiple additional images
        extra_images = request.FILES.getlist('additional_images')
        for img in extra_images:
            ProductImage.objects.create(product=product, image=img)

        messages.success(request, f"Product '{product.name}' added successfully.")
        return redirect('dashboard:products')

    return render(request, 'dashboard/product_form.html', {'categories': categories, 'action': 'Add'})


@admin_required
def admin_product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    categories = Category.objects.all()

    if request.method == 'POST':
        product.name = request.POST.get('name', '').strip()
        category_id = request.POST.get('category_id')
        product.category = get_object_or_404(Category, id=category_id)
        product.brand = request.POST.get('brand', '').strip()
        product.description = request.POST.get('description', '').strip()
        product.price = request.POST.get('price')
        product.discount_price = request.POST.get('discount_price') or None
        product.stock = request.POST.get('stock', 0)
        product.sizes = request.POST.get('sizes', '').strip()
        product.colors = request.POST.get('colors', '').strip()
        product.is_featured = request.POST.get('is_featured') == 'on'
        product.is_active = request.POST.get('is_active') == 'on'

        if 'main_image' in request.FILES:
            product.main_image = request.FILES['main_image']

        product.save()

        extra_images = request.FILES.getlist('additional_images')
        for img in extra_images:
            ProductImage.objects.create(product=product, image=img)

        messages.success(request, f"Product '{product.name}' updated successfully.")
        return redirect('dashboard:products')

    context = {
        'product': product,
        'categories': categories,
        'action': 'Edit',
    }
    return render(request, 'dashboard/product_form.html', context)


@admin_required
def admin_product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted.")
    return redirect('dashboard:products')


@admin_required
def admin_stock_update(request, pk):
    if request.method == 'POST':
        product = get_object_or_404(Product, pk=pk)
        new_stock = request.POST.get('stock')
        if new_stock is not None:
            product.stock = int(new_stock)
            product.save()
            messages.success(request, f"Stock for {product.name} updated to {product.stock}.")
    return redirect('dashboard:products')


# Category Management
@admin_required
def admin_category_list(request):
    categories = Category.objects.annotate(prod_count=Count('products')).all()
    return render(request, 'dashboard/categories.html', {'categories': categories})


@admin_required
def admin_category_add(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image')

        Category.objects.create(name=name, description=description, image=image)
        messages.success(request, f"Category '{name}' created successfully.")
        return redirect('dashboard:categories')
    return render(request, 'dashboard/category_form.html', {'action': 'Add'})


@admin_required
def admin_category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.name = request.POST.get('name', '').strip()
        category.description = request.POST.get('description', '').strip()
        if 'image' in request.FILES:
            category.image = request.FILES['image']
        category.save()
        messages.success(request, f"Category '{category.name}' updated.")
        return redirect('dashboard:categories')
    return render(request, 'dashboard/category_form.html', {'category': category, 'action': 'Edit'})


@admin_required
def admin_category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    category.delete()
    messages.success(request, "Category deleted.")
    return redirect('dashboard:categories')


# Order Management
@admin_required
def admin_order_list(request):
    status_filter = request.GET.get('status', '')
    orders = Order.objects.all().select_related('user')
    if status_filter:
        orders = orders.filter(order_status=status_filter)
    return render(request, 'dashboard/orders.html', {'orders': orders, 'status_filter': status_filter})


@admin_required
def admin_order_detail(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    if request.method == 'POST':
        new_status = request.POST.get('order_status')
        new_payment_status = request.POST.get('payment_status')
        if new_status in dict(Order.ORDER_STATUS_CHOICES):
            order.order_status = new_status
        if new_payment_status in dict(Order.PAYMENT_STATUS_CHOICES):
            order.payment_status = new_payment_status
        order.save()
        messages.success(request, f"Order #{order.order_number} status updated to '{order.order_status}'.")
        return redirect('dashboard:order_detail', order_number=order.order_number)

    context = {
        'order': order,
        'status_choices': Order.ORDER_STATUS_CHOICES,
        'payment_status_choices': Order.PAYMENT_STATUS_CHOICES,
    }
    return render(request, 'dashboard/order_detail.html', context)


# Customer Management
@admin_required
def admin_customer_list(request):
    customers = CustomUser.objects.filter(is_staff=False).annotate(order_count=Count('orders'))
    return render(request, 'dashboard/customers.html', {'customers': customers})


@admin_required
def admin_customer_toggle_active(request, pk):
    customer = get_object_or_404(CustomUser, pk=pk, is_staff=False)
    customer.is_active = not customer.is_active
    customer.save()
    status_str = "activated" if customer.is_active else "deactivated"
    messages.success(request, f"Customer account for {customer.email} {status_str}.")
    return redirect('dashboard:customers')


# Review Moderation
@admin_required
def admin_review_list(request):
    reviews = Review.objects.select_related('product', 'user').all()
    return render(request, 'dashboard/reviews.html', {'reviews': reviews})


@admin_required
def admin_review_delete(request, pk):
    review = get_object_or_404(Review, pk=pk)
    review.delete()
    messages.success(request, "Review deleted.")
    return redirect('dashboard:reviews')
