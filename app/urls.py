from django.urls import path
from . import views

app_name = 'app'

urlpatterns = [
    # Home
    path('', views.home, name='home'),

    # Products
    path('products/', views.product_list, name='product_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('category/<slug:slug>/', views.category_detail, name='category_detail'),

    # Cart
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/', views.cart_add, name='cart_add'),
    path('cart/update/', views.cart_update, name='cart_update'),
    path('cart/remove/', views.cart_remove, name='cart_remove'),

    # Checkout & Orders
    path('checkout/', views.checkout, name='checkout'),
    path('orders/', views.order_list, name='order_list'),
    path('order/<str:order_number>/', views.order_detail, name='order_detail'),

    # Wishlist
    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('wishlist/toggle/', views.wishlist_toggle, name='wishlist_toggle'),

    # Auth
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Profile
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit, name='profile_edit'),
    path('addresses/', views.address_list, name='address_list'),
    path('addresses/add/', views.address_add, name='address_add'),

    # Reviews
    path('review/<int:product_id>/', views.add_review, name='add_review'),

    # Search
    path('search/', views.search, name='search'),
    path('search/autocomplete/', views.search_autocomplete, name='search_autocomplete'),

    # Courses
    path('courses/', views.course_list, name='course_list'),
    path('course/<slug:slug>/', views.course_detail, name='course_detail'),

    # Services
    path('services/', views.service_list, name='service_list'),
    path('service/<slug:slug>/', views.service_detail, name='service_detail'),
    path('service/<int:service_id>/request/', views.service_request_create, name='service_request_create'),

    # Pages
    path('page/<slug:slug>/', views.page_detail, name='page_detail'),
    path('contact/', views.contact, name='contact'),
    path('about/', views.about, name='about'),
    path('faq/', views.faq_list, name='faq'),

    # API
    path('api/districts/', views.get_districts, name='get_districts'),
    path('api/newsletter/', views.newsletter_subscribe, name='newsletter_subscribe'),
    path('api/notifications/', views.notifications_list, name='notifications_list'),
    path('api/notifications/read/', views.notification_mark_read, name='notification_mark_read'),
]