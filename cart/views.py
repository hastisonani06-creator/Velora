from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from products.models import Product
from .models import Cart, CartItem

def _get_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        session_key = request.session.session_key
        cart, _ = Cart.objects.get_or_create(session_key=session_key)
    return cart


def cart_view(request):
    cart = _get_cart(request)
    cart_items = cart.items.select_related('product').all()

    context = {
        'cart': cart,
        'cart_items': cart_items,
    }
    return render(request, 'cart/cart.html', context)


def cart_add_view(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)

    if not product.in_stock:
        messages.error(request, "Sorry, this product is currently out of stock.")
        return redirect('products:detail', slug=product.slug)

    cart = _get_cart(request)

    quantity = int(request.POST.get('quantity', 1))
    size = request.POST.get('size', '').strip()
    color = request.POST.get('color', '').strip()

    if quantity < 1:
        quantity = 1

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        size=size,
        color=color,
        defaults={'quantity': quantity}
    )

    if not created:
        new_quantity = cart_item.quantity + quantity
        if new_quantity > product.stock:
            messages.warning(request, f"Maximum available stock for {product.name} is {product.stock}.")
            cart_item.quantity = product.stock
        else:
            cart_item.quantity = new_quantity
        cart_item.save()
    else:
        if quantity > product.stock:
            cart_item.quantity = product.stock
            cart_item.save()
            messages.warning(request, f"Added maximum available stock ({product.stock}) to cart.")

    messages.success(request, f"Added {product.name} to your shopping cart!")

    if request.POST.get('action') == 'buy_now':
        return redirect('cart:cart')

    return redirect('cart:cart')


def cart_update_view(request, item_id):
    cart = _get_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)

    action = request.POST.get('action', '')
    quantity = int(request.POST.get('quantity', cart_item.quantity))

    if action == 'increase':
        quantity = cart_item.quantity + 1
    elif action == 'decrease':
        quantity = cart_item.quantity - 1

    if quantity <= 0:
        cart_item.delete()
        messages.info(request, "Item removed from cart.")
    else:
        if quantity > cart_item.product.stock:
            messages.error(request, f"Cannot order more than available stock ({cart_item.product.stock}).")
            cart_item.quantity = cart_item.product.stock
        else:
            cart_item.quantity = quantity
        cart_item.save()
        messages.success(request, "Cart updated.")

    return redirect('cart:cart')


def cart_remove_view(request, item_id):
    cart = _get_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
    cart_item.delete()
    messages.success(request, "Item removed from cart.")
    return redirect('cart:cart')
