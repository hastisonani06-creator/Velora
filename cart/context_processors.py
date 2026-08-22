from .models import Cart

def cart_context(request):
    cart = None
    cart_count = 0
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
    else:
        session_key = request.session.session_key
        if session_key:
            cart = Cart.objects.filter(session_key=session_key).first()
    
    if cart:
        cart_count = cart.total_items

    return {
        'user_cart': cart,
        'cart_count': cart_count,
    }
