from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse

from .models import Book, Cart, Order, OrderItem, UserProfile
from .ai_module.book_summary_generator import get_book_summary


# =========================
# 🛒 COMMON CART FUNCTION
# =========================
def get_cart_items(request):
    if not request.session.session_key:
        request.session.create()
    return Cart.objects.filter(session_id=request.session.session_key)


# =========================
# 🏠 HOME
# =========================
def home(request):
    query = request.GET.get('q')
    category = request.GET.get('category')
    books = Book.objects.all()
    if query:
        books = books.filter(title__icontains=query)
    if category:
        books = books.filter(category__iexact=category)
    cart_items = get_cart_items(request)
    cart_count = sum(item.quantity for item in cart_items)
    return render(request, 'home.html', {'books': books, 'cart_count': cart_count})


# =========================
# 📖 BOOK DETAIL
# =========================
def book_detail(request, id):
    book = get_object_or_404(Book, id=id)
    try:
        summary = get_book_summary(book.title, book.description)
    except Exception:
        summary = None
    cart_items = get_cart_items(request)
    cart_count = sum(item.quantity for item in cart_items)
    return render(request, "book_detail.html", {
        "book": book,
        "summary": summary,
        "cart_count": cart_count
    })


# =========================
# 🤖 AI SUMMARY API
# =========================
def ai_summary_api(request, id):
    book = get_object_or_404(Book, id=id)
    try:
        summary = get_book_summary(book.title, book.description)
    except Exception:
        summary = "AI not available"
    return JsonResponse({"title": book.title, "summary": summary})


# =========================
# 🤖 AI RECOMMENDATION
# =========================
def ai_recommend_books(request):
    books = Book.objects.all()[:5]
    data = [{"title": book.title, "price": float(book.price)} for book in books]
    return JsonResponse({"recommendations": data})


# =========================
# 🛒 ADD TO CART
# =========================
def add_to_cart_view(request, id):
    if not request.session.session_key:
        request.session.create()
    book = get_object_or_404(Book, id=id)
    cart_item, created = Cart.objects.get_or_create(
        session_id=request.session.session_key,
        book=book
    )
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    return redirect('cart')


# =========================
# 🛒 CART VIEW
# =========================
def cart_view(request):
    cart_items = get_cart_items(request)
    for item in cart_items:
        item.item_total = item.book.price * item.quantity
    total = sum(item.item_total for item in cart_items)
    return render(request, 'cart.html', {'cart_items': cart_items, 'total': total})


# =========================
# ❌ REMOVE FROM CART
# =========================
def remove_from_cart_view(request, id):
    cart_item = get_object_or_404(Cart, id=id)
    if cart_item.session_id == request.session.session_key:
        cart_item.delete()
    return redirect('cart')


# =========================
# 💳 CHECKOUT
# =========================
def checkout(request):
    cart_items = get_cart_items(request)
    if not cart_items.exists():
        return render(request, 'checkout.html', {'message': "Cart is empty.", 'total': 0})
    total = sum(item.book.price * item.quantity for item in cart_items)
    items = list(cart_items)
    return render(request, 'checkout.html', {'total': total, 'items': items})


# =========================
# ✅ PLACE ORDER
# =========================
def place_order(request):
    if request.method == 'POST':
        if not request.session.session_key:
            request.session.create()

        current_session = request.session.session_key
        cart_items = Cart.objects.filter(session_id=current_session)

        if not cart_items.exists():
            return redirect('cart')

        total = sum(item.book.price * item.quantity for item in cart_items)
        payment_method = request.POST.get('payment_method', 'COD')

        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            session_id=current_session,
            total=total,
            payment_method=payment_method,
            status='Pending'
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                book=item.book,
                quantity=item.quantity,
                price=item.book.price
            )

        Cart.objects.filter(session_id=current_session).delete()

        return render(request, 'order_success.html', {
            'order': order,
            'total': total,
            'payment_method': payment_method
        })

    return redirect('checkout')


# =========================
# 📜 ORDER HISTORY
# =========================
@login_required
def order_history(request):
    Order.objects.filter(
        session_id=request.session.session_key,
        user=None
    ).update(user=request.user)

    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'order_history.html', {'orders': orders})


# =========================
# ❌ CANCEL ORDER
# =========================
@login_required
def cancel_order(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.can_cancel():
        order.status = 'Cancelled'
        order.save()
        messages.success(request, f"Order #{order.id} has been cancelled successfully.")
    else:
        messages.error(request, f"Order #{order.id} cannot be cancelled — it is already {order.status}.")
    return redirect('order_history')


# =========================
# ✅ CONFIRM RECEIVED
# =========================
@login_required
def confirm_received(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if request.method == 'POST' and order.status == 'Delivered':
        order.status = 'Received'
        order.save()
        messages.success(request, f"Order #{order.id} marked as received. Thank you!")
    else:
        messages.error(request, f"Order #{order.id} cannot be confirmed yet.")
    return redirect('order_history')


# =========================
# 👤 PROFILE
# =========================
@login_required
def profile_view(request):
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        profile.phone = request.POST.get('phone', '')
        profile.address = request.POST.get('address', '')
        profile.city = request.POST.get('city', '')
        if 'profile_pic' in request.FILES:
            profile.profile_pic = request.FILES['profile_pic']
        profile.save()

        email = request.POST.get('email', '')
        if email:
            request.user.email = email
            request.user.save()

        messages.success(request, "Profile updated successfully!")
        return redirect('profile')

    orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    return render(request, 'profile.html', {'profile': profile, 'orders': orders})


# =========================
# 🔐 LOGIN
# =========================
def login_view(request):
    error = None
    if request.method == 'POST':
        old_session_key = request.session.session_key
        user = authenticate(
            request,
            username=request.POST.get('username'),
            password=request.POST.get('password')
        )
        if user:
            login(request, user)
            if old_session_key and old_session_key != request.session.session_key:
                Cart.objects.filter(session_id=old_session_key).update(
                    session_id=request.session.session_key
                )
            return redirect('home')
        else:
            error = "Invalid username or password."
    return render(request, 'login.html', {'error': error})


# =========================
# 📝 REGISTER
# =========================
def register_view(request):
    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email', '')
        if User.objects.filter(username=username).exists():
            error = "Username already taken."
        else:
            User.objects.create_user(username=username, password=password, email=email)
            return redirect('login')
    return render(request, 'register.html', {'error': error})


# =========================
# 🚪 LOGOUT
# =========================
def logout_view(request):
    logout(request)
    return redirect('home')


# =========================
# 🧪 TEST GEMINI
# =========================
def test_gemini(request):
    import os
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return JsonResponse({"error": "GEMINI_API_KEY is None"})
    try:
        import google.generativeai as genai
        genai.configure(api_key=key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content("Say hello in one sentence.")
        return JsonResponse({"success": response.text})
    except Exception as e:
        return JsonResponse({"error": str(e)})


# =========================
# 🔍 DEBUG ORDERS
# =========================
def debug_orders(request):
    all_orders = list(Order.objects.values(
        'id', 'user_id', 'session_id', 'total', 'created_at'
    ).order_by('-id')[:10])
    for o in all_orders:
        o['created_at'] = str(o['created_at'])
    return JsonResponse({
        'current_user': str(request.user),
        'current_session': request.session.session_key,
        'last_10_orders': all_orders
    })