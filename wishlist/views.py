from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from products.models import Product
from .models import Wishlist, WishlistItem
from cart.models import Cart, CartItem

@login_required
def wishlist_view(request):
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    items = wishlist.items.select_related('product').all()

    context = {
        'items': items,
    }
    return render(request, 'wishlist/wishlist.html', context)


@login_required
def wishlist_toggle_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)

    item = WishlistItem.objects.filter(wishlist=wishlist, product=product).first()
    if item:
        item.delete()
        messages.info(request, f"Removed {product.name} from your wishlist.")
    else:
        WishlistItem.objects.create(wishlist=wishlist, product=product)
        messages.success(request, f"Added {product.name} to your wishlist!")

    next_url = request.META.get('HTTP_REFERER')
    if next_url:
        return redirect(next_url)
    return redirect('wishlist:wishlist')


@login_required
def wishlist_move_to_cart_view(request, item_id):
    wishlist = get_object_or_404(Wishlist, user=request.user)
    wishlist_item = get_object_or_404(WishlistItem, id=item_id, wishlist=wishlist)
    product = wishlist_item.product

    if not product.in_stock:
        messages.error(request, "Product is currently out of stock.")
        return redirect('wishlist:wishlist')

    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1}
    )
    if not created:
        cart_item.quantity += 1
        cart_item.save()

    wishlist_item.delete()
    messages.success(request, f"Moved {product.name} to your shopping cart!")
    return redirect('cart:cart')
