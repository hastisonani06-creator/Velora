from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from products.models import Product
from .models import Review

@login_required
def add_review_view(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id, is_active=True)
        rating = int(request.POST.get('rating', 5))
        title = request.POST.get('title', '').strip()
        comment = request.POST.get('comment', '').strip()

        if not title or not comment:
            messages.error(request, "Please fill in review title and comment.")
            return redirect('products:detail', slug=product.slug)

        review, created = Review.objects.update_or_create(
            product=product,
            user=request.user,
            defaults={
                'rating': rating,
                'title': title,
                'comment': comment
            }
        )

        if created:
            messages.success(request, "Thank you! Your product review has been published.")
        else:
            messages.success(request, "Your review has been updated successfully.")

        return redirect('products:detail', slug=product.slug)

    return redirect('products:home')
