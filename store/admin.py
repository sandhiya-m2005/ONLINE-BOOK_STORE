from django.contrib import admin
from .models import Book, Cart, Order, OrderItem, UserProfile

admin.site.register(Book)
admin.site.register(Cart)
admin.site.register(UserProfile)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'total', 'status', 'payment_method', 'created_at']
    list_filter = ['status', 'payment_method']
    list_editable = ['status']  # ← Change status directly from the list!
    ordering = ['-created_at']

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'book', 'quantity', 'price']