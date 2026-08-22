import uuid
from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from cart.models import Cart
from accounts.models import Address
from .models import Order, OrderItem, Payment

def generate_order_number():
    date_str = datetime.now().strftime('%Y%m%d')
    random_str = str(uuid.uuid4().hex[:6]).upper()
    return f"ORD-{date_str}-{random_str}"


@login_required
def checkout_view(request):
    cart = Cart.objects.filter(user=request.user).first()
    if not cart or cart.items.count() == 0:
        messages.warning(request, "Your shopping cart is empty.")
        return redirect('cart:cart')

    # Validate stock before checkout
    for item in cart.items.all():
        if not item.product.in_stock:
            messages.error(request, f"Sorry, '{item.product.name}' is out of stock. Please remove it from cart to proceed.")
            return redirect('cart:cart')
        if item.quantity > item.product.stock:
            messages.error(request, f"Stock updated! Only {item.product.stock} units of '{item.product.name}' left. Please adjust quantity.")
            return redirect('cart:cart')

    addresses = request.user.addresses.all()
    default_address = addresses.filter(is_default=True).first() or addresses.first()

    context = {
        'cart': cart,
        'addresses': addresses,
        'default_address': default_address,
    }
    return render(request, 'orders/checkout.html', context)


@login_required
@transaction.atomic
def place_order_view(request):
    if request.method != 'POST':
        return redirect('orders:checkout')

    cart = Cart.objects.filter(user=request.user).first()
    if not cart or cart.items.count() == 0:
        messages.warning(request, "Your shopping cart is empty.")
        return redirect('cart:cart')

    address_id = request.POST.get('address_id')
    payment_method = request.POST.get('payment_method', 'COD')

    if address_id and address_id != 'new':
        address = get_object_or_404(Address, id=address_id, user=request.user)
        full_name = address.full_name
        mobile = address.mobile
        email = address.email or request.user.email
        address_line = address.address_line
        city = address.city
        state = address.state
        pincode = address.pincode
    else:
        full_name = request.POST.get('full_name', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        email = request.POST.get('email', '').strip() or request.user.email
        address_line = request.POST.get('address_line', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()

        if not all([full_name, mobile, address_line, city, state, pincode]):
            messages.error(request, "Please fill in all address fields.")
            return redirect('orders:checkout')

        # Optionally save as default address if checkbox is ticked
        if request.POST.get('save_address') == 'on':
            Address.objects.create(
                user=request.user,
                full_name=full_name,
                mobile=mobile,
                email=email,
                address_line=address_line,
                city=city,
                state=state,
                pincode=pincode,
                is_default=True
            )

    # Re-validate stock for all items atomically
    for item in cart.items.all():
        if item.quantity > item.product.stock:
            messages.error(request, f"Insufficient stock for {item.product.name}. Stock available: {item.product.stock}.")
            return redirect('cart:cart')

    order_num = generate_order_number()

    order = Order.objects.create(
        order_number=order_num,
        user=request.user,
        full_name=full_name,
        mobile=mobile,
        email=email,
        address_line=address_line,
        city=city,
        state=state,
        pincode=pincode,
        subtotal=cart.subtotal,
        discount_amount=cart.discount_savings,
        shipping_fee=cart.shipping_charge,
        total_amount=cart.grand_total,
        payment_method=payment_method,
        payment_status='Paid' if payment_method == 'ONLINE' else 'Pending',
        order_status=Order.STATUS_PENDING
    )

    # Create OrderItems and reduce product stock
    for item in cart.items.all():
        OrderItem.objects.create(
            order=order,
            product=item.product,
            product_name=item.product.name,
            price=item.get_item_effective_price,
            quantity=item.quantity,
            size=item.size,
            color=item.color
        )
        # Deduct stock
        item.product.stock -= item.quantity
        item.product.save()

    # Record Payment
    Payment.objects.create(
        order=order,
        payment_method=payment_method,
        transaction_id=f"TXN-{uuid.uuid4().hex[:10].upper()}",
        amount=order.total_amount,
        status='Success' if payment_method == 'ONLINE' else 'Pending'
    )

    # Clear cart
    cart.items.all().delete()

    messages.success(request, f"Order placed successfully! Your Order ID is #{order.order_number}.")
    return redirect('orders:success', order_number=order.order_number)


@login_required
def order_success_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'orders/order_success.html', {'order': order})


@login_required
def order_history_view(request):
    orders = request.user.orders.all().prefetch_related('items')
    return render(request, 'orders/order_history.html', {'orders': orders})


@login_required
def order_detail_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'orders/order_detail.html', {'order': order})


@login_required
def order_cancel_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    if order.order_status in [Order.STATUS_PENDING, Order.STATUS_CONFIRMED]:
        with transaction.atomic():
            order.order_status = Order.STATUS_CANCELLED
            order.save()
            # Restore stock
            for item in order.items.all():
                if item.product:
                    item.product.stock += item.quantity
                    item.product.save()
        messages.success(request, f"Order #{order.order_number} has been cancelled and stock restored.")
    else:
        messages.error(request, "This order cannot be cancelled at its current status.")

    return redirect('orders:detail', order_number=order.order_number)
