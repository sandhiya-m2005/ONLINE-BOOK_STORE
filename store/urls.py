from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from store import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('book/<int:id>/', views.book_detail, name='book_detail'),
    path('add-to-cart/<int:id>/', views.add_to_cart_view, name='add_to_cart'),
    path('remove-from-cart/<int:id>/', views.remove_from_cart_view, name='remove_from_cart'),
    path('cart/', views.cart_view, name='cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('place-order/', views.place_order, name='place_order'),
    path('order-history/', views.order_history, name='order_history'),
    path('cancel-order/<int:order_id>/', views.cancel_order, name='cancel_order'),
    path('confirm-received/<int:order_id>/', views.confirm_received, name='confirm_received'),
    path('profile/', views.profile_view, name='profile'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('ai-summary/<int:id>/', views.ai_summary_api, name='ai_summary_api'),
    path('ai-recommend/', views.ai_recommend_books, name='ai_recommend_books'),
    path('test-gemini/', views.test_gemini, name='test_gemini'),
    path('debug-orders/', views.debug_orders, name='debug_orders'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)