from django.db import models
from django.conf import settings
from products.models import Product
from decimal import Decimal

class Cart(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='carts')
    session_key = models.CharField(max_length=40, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart {self.id} for {self.user or self.session_key}"

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def subtotal(self):
        return sum(item.quantity * item.product.price for item in self.items.all())

    @property
    def effective_subtotal(self):
        return sum(item.get_item_effective_price * item.quantity for item in self.items.all())

    @property
    def discount_savings(self):
        return self.subtotal - self.effective_subtotal

    @property
    def shipping_charge(self):
        if self.effective_subtotal > Decimal('1000.00') or self.items.count() == 0:
            return Decimal('0.00')
        return Decimal('99.00')

    @property
    def grand_total(self):
        return self.effective_subtotal + self.shipping_charge


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    size = models.CharField(max_length=50, blank=True, default='')
    color = models.CharField(max_length=50, blank=True, default='')

    def __str__(self):
        return f"{self.quantity} x {self.product.name} ({self.size}/{self.color})"

    @property
    def get_item_effective_price(self):
        return self.product.get_effective_price

    @property
    def get_item_total_price(self):
        return self.get_item_effective_price * self.quantity
