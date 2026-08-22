from .models import Wishlist

def wishlist_context(request):
    wishlist_count = 0
    if request.user.is_authenticated:
        wishlist = Wishlist.objects.filter(user=request.user).first()
        if wishlist:
            wishlist_count = wishlist.total_items
    return {
        'wishlist_count': wishlist_count
    }
