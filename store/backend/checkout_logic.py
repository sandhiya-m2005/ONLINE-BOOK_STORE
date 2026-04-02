from store.models import Cart


def process_checkout(request):

    # ✅ Get correct cart
    if request.user.is_authenticated:
        cart_items = Cart.objects.filter(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()

        cart_items = Cart.objects.filter(
            session_id=request.session.session_key
        )

    # ❌ Empty cart
    if not cart_items.exists():
        return {
            "status": False,
            "message": "Cart is empty",
            "total": 0
        }

    # ✅ Calculate total
    total = sum(item.book.price * item.quantity for item in cart_items)

    # ⚠️ Store items BEFORE delete (optional improvement)
    items = list(cart_items)

    # ✅ Clear cart
    cart_items.delete()

    return {
        "status": True,
        "message": "Order Placed Successfully!",
        "total": total,
        "items": items
    }