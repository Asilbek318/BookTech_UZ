from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q, Avg, Count
from django.core.paginator import Paginator
from django.utils import timezone
from .models import (
    User, Address,
    Category, Brand, Product, ProductImage, ProductVariant, ProductReview, Wishlist, RecentlyViewed,
    Cart, CartItem, Coupon, Order, OrderItem,
    PaymentMethod, Transaction,
    ChatSession, ChatMessage, FAQ,
    Course, CourseCategory, CourseEnrollment,
    Service, ServiceCategory, ServiceRequest,
    SiteSettings, Banner, Page, Newsletter, ContactMessage, Region, District, Notification)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def get_cart(request):
    """Foydalanuvchi yoki sessiya uchun savatcha olish"""
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        cart, created = Cart.objects.get_or_create(session_key=session_key)
    return cart


def get_site_settings():
    """Sayt sozlamalarini olish"""
    return SiteSettings.load()




# ============================================================================
# HOME - Bosh sahifa
# ============================================================================




def home(request):
    """Bosh sahifa"""
    context = {
        'banners': Banner.objects.filter(is_active=True, position='hero')[:5],
        'categories': Category.objects.filter(is_active=True, parent=None)[:8],
        'featured_products': Product.objects.filter(is_active=True, is_featured=True)[:8],
        'new_products': Product.objects.filter(is_active=True, is_new=True)[:8],
        'bestseller_products': Product.objects.filter(is_active=True, is_bestseller=True)[:8],
        'brands': Brand.objects.filter(is_active=True, is_featured=True)[:12],
        'featured_courses': Course.objects.filter(status='active', is_featured=True)[:4],
        'settings': get_site_settings(),
    }
    return render(request, 'app/home.html', context)



# ============================================================================
# PRODUCTS - Mahsulotlar
# ============================================================================



def product_list(request):
    """Mahsulotlar ro'yxati"""
    products = Product.objects.filter(is_active=True, status='active')

    # Filtrlash
    category_slug = request.GET.get('category')
    brand_slug = request.GET.get('brand')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    sort = request.GET.get('sort', '-created_at')
    q = request.GET.get('q')

    # TUZATILDI: get_object_or_404 o'rniga try/except
    if category_slug:
        try:
            category = Category.objects.get(slug=category_slug, is_active=True)
            products = products.filter(Q(category=category) | Q(category__parent=category))
        except Category.DoesNotExist:
            products = products.none()

    if brand_slug:
        products = products.filter(brand__slug=brand_slug)

    if min_price:
        products = products.filter(price__gte=min_price)

    if max_price:
        products = products.filter(price__lte=max_price)

    if q:
        products = products.filter(
            Q(name__icontains=q) |
            Q(description__icontains=q) |
            Q(sku__icontains=q)
        )

    # Saralash

    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    elif sort == 'popular':
        products = products.order_by('-sales_count')
    elif sort == 'rating':
        products = products.annotate(avg_rating=Avg('reviews__rating')).order_by('-avg_rating')
    else:
        products = products.order_by('-created_at')

    # Pagination

    paginator = Paginator(products, 20)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)

    context = {
        'products': products,
        'categories': Category.objects.filter(is_active=True, parent=None),
        'brands': Brand.objects.filter(is_active=True),
        'current_category': category_slug,
        'current_brand': brand_slug,
        'current_sort': sort,
        'query': q,
    }
    return render(request, 'app/products/product_list.html', context)


def product_detail(request, slug):
    """Mahsulot tafsilotlari"""
    product = get_object_or_404(Product, slug=slug, is_active=True)

    # Ko'rishlar sonini oshirish

    product.views_count += 1
    product.save(update_fields=['views_count'])

    # Oxirgi ko'rilganlar ro'yxatiga qo'shish

    if request.user.is_authenticated:
        RecentlyViewed.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={'viewed_at': timezone.now()}
        )

    # O'xshash mahsulotlar

    related_products = Product.objects.filter(
        category=product.category,
        is_active=True
    ).exclude(id=product.id)[:8]

    # Sharhlar

    reviews = product.reviews.filter(is_approved=True)

    context = {
        'product': product,
        'images': product.images.all(),
        'variants': product.variants.filter(is_active=True),
        'reviews': reviews,
        'related_products': related_products,
        'in_wishlist': request.user.is_authenticated and Wishlist.objects.filter(user=request.user,
                                                                                 product=product).exists(),
    }
    return render(request, 'app/products/product_detail.html', context)


def category_detail(request, slug):
    """Kategoriya sahifasi"""
    category = get_object_or_404(Category, slug=slug, is_active=True)
    products = Product.objects.filter(
        Q(category=category) | Q(category__parent=category),
        is_active=True)

    # Pagination

    paginator = Paginator(products, 20)
    page = request.GET.get('page', 1)
    products = paginator.get_page(page)

    context = {
        'category': category,
        'products': products,
        'subcategories': category.children.filter(is_active=True),
    }
    return render(request, 'app/products/category_detail.html', context)


# ============================================================================
# CART - Savatcha
# ============================================================================


def cart_view(request):
    """Savatcha sahifasi"""
    cart = get_cart(request)
    context = {
        'cart': cart,
        'cart_items': cart.items.select_related('product', 'variant'),
    }
    return render(request, 'app/orders/cart.html', context)


@require_POST
def cart_add(request):
    """Savatchaga qo'shish (AJAX)"""
    product_id = request.POST.get('product_id')
    variant_id = request.POST.get('variant_id')
    quantity = int(request.POST.get('quantity', 1))

    product = get_object_or_404(Product, id=product_id, is_active=True)
    variant = None
    if variant_id:
        variant = get_object_or_404(ProductVariant, id=variant_id)

    cart = get_cart(request)

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        variant=variant,
        defaults={'quantity': quantity}
    )

    if not created:
        cart_item.quantity += quantity
        cart_item.save()

    return JsonResponse({
        'success': True,
        'message': 'Mahsulot savatchaga qo\'shildi',
        'cart_total': cart.total_items,
    })


@require_POST
def cart_update(request):
    """Savatcha yangilash (AJAX)"""
    item_id = request.POST.get('item_id')
    quantity = int(request.POST.get('quantity', 1))

    cart = get_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)

    if quantity > 0:
        cart_item.quantity = quantity
        cart_item.save()
    else:
        cart_item.delete()

    return JsonResponse({
        'success': True,
        'cart_total': cart.total_items,
        'cart_sum': float(cart.total),
        'item_total': float(cart_item.total_price) if quantity > 0 else 0,
    })


@require_POST
def cart_remove(request):
    """Savatchadan o'chirish (AJAX)"""
    item_id = request.POST.get('item_id')

    cart = get_cart(request)
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
    cart_item.delete()

    return JsonResponse({
        'success': True,
        'message': 'Mahsulot o\'chirildi',
        'cart_total': cart.total_items,
        'cart_sum': float(cart.total),
    })



# ============================================================================
# CHECKOUT - Buyurtma berish
# ============================================================================


@login_required
def checkout(request):
    """Checkout sahifasi"""
    cart = get_cart(request)

    if cart.total_items == 0:
        messages.warning(request, 'Savatchangiz bo\'sh')
        return redirect('app:cart')

    if request.method == 'POST':
        # Buyurtma yaratish
        order = Order.objects.create(
            user=request.user,
            customer_name=request.POST.get('name'),
            customer_email=request.POST.get('email'),
            customer_phone=request.POST.get('phone'),
            shipping_region=request.POST.get('region'),
            shipping_district=request.POST.get('district'),
            shipping_address=request.POST.get('address'),
            delivery_type=request.POST.get('delivery_type', 'delivery'),
            customer_note=request.POST.get('note', ''),
            subtotal=cart.total,
            total=cart.total,
            ip_address=request.META.get('REMOTE_ADDR'),)

        # Buyurtma elementlarini yaratish

        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                variant=item.variant,
                product_name=item.product.name,
                product_sku=item.product.sku,
                unit_price=item.unit_price,
                quantity=item.quantity,
                total_price=item.total_price,)

            # Ombordagi sonni kamaytirish

            item.product.stock -= item.quantity
            item.product.sales_count += item.quantity
            item.product.save()

        # Savatchani tozalash

        cart.clear()

        messages.success(request, f'Buyurtmangiz qabul qilindi! #{order.order_number}')
        return redirect('app:order_detail', order_number=order.order_number)

    context = {
        'cart': cart,
        'cart_items': cart.items.select_related('product'),
        'regions': Region.objects.filter(is_active=True),
        'addresses': request.user.addresses.all(),
        'payment_methods': PaymentMethod.objects.filter(is_active=True),
    }
    return render(request, 'app/orders/checkout.html', context)


@login_required
def order_list(request):
    """Buyurtmalar ro'yxati"""
    orders = Order.objects.filter(user=request.user)

    context = {
        'orders': orders,
    }
    return render(request, 'app/orders/order_list.html', context)


@login_required
def order_detail(request, order_number):
    """Buyurtma tafsilotlari"""
    order = get_object_or_404(Order, order_number=order_number, user=request.user)

    context = {
        'order': order,
        'items': order.items.all(),
    }
    return render(request, 'app/orders/order_detail.html', context)



# ============================================================================
# WISHLIST - Sevimlilar
# ============================================================================


@login_required
def wishlist_view(request):
    """Sevimlilar ro'yxati"""
    wishlist = Wishlist.objects.filter(user=request.user).select_related('product')

    context = {
        'wishlist': wishlist,
    }
    return render(request, 'app/products/wishlist.html', context)


@login_required
@require_POST
def wishlist_toggle(request):
    """Sevimlilarga qo'shish/o'chirish (AJAX)"""
    product_id = request.POST.get('product_id')
    product = get_object_or_404(Product, id=product_id)

    wishlist_item, created = Wishlist.objects.get_or_create(
        user=request.user,
        product=product
    )

    if not created:
        wishlist_item.delete()
        return JsonResponse({'success': True, 'action': 'removed'})

    return JsonResponse({'success': True, 'action': 'added'})


# ============================================================================
# AUTH - Autentifikatsiya
# ============================================================================


def login_view(request):
    """Kirish sahifasi"""

    if request.user.is_authenticated:
        return redirect('app:home')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # Sessiya savatchasini user'ga birlashtirish

            session_key = request.session.session_key
            if session_key:
                try:
                    session_cart = Cart.objects.get(session_key=session_key)
                    user_cart, created = Cart.objects.get_or_create(user=user)

                    for item in session_cart.items.all():
                        cart_item, created = CartItem.objects.get_or_create(
                            cart=user_cart,
                            product=item.product,
                            variant=item.variant,
                            defaults={'quantity': item.quantity})
                        if not created:
                            cart_item.quantity += item.quantity
                            cart_item.save()

                    session_cart.delete()
                except Cart.DoesNotExist:
                    pass

            messages.success(request, f'Xush kelibsiz, {user.first_name or user.username}!')
            next_url = request.GET.get('next', 'app:home')
            return redirect(next_url)
        else:
            messages.error(request, 'Login yoki parol noto\'g\'ri')

    return render(request, 'app/accounts/login.html')


def register_view(request):

    """Ro'yxatdan o'tish"""

    if request.user.is_authenticated:
        return redirect('app:home')

    if request.method == 'POST':
        username = request.POST.get('username')
        phone = request.POST.get('phone')
        email = request.POST.get('email', '')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')

        # Validatsiya

        if password != password2:
            messages.error(request, 'Parollar mos kelmadi')
            return render(request, 'app/accounts/register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Bu username allaqachon mavjud')
            return render(request, 'app/accounts/register.html')

        if User.objects.filter(phone=phone).exists():
            messages.error(request, 'Bu telefon raqam allaqachon ro\'yxatdan o\'tgan')
            return render(request, 'app/accounts/register.html')

        # User yaratish

        user = User.objects.create_user(
            username=username,
            phone=phone,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,)

        login(request, user)
        messages.success(request, 'Ro\'yxatdan muvaffaqiyatli o\'tdingiz!')
        return redirect('app:home')

    return render(request, 'app/accounts/register.html')


@login_required

def logout_view(request):
    """Chiqish"""
    logout(request)
    messages.success(request, 'Tizimdan chiqdingiz')
    return redirect('app:home')


# ============================================================================
# PROFILE - Profil
# ============================================================================


@login_required
def profile_view(request):
    """Profil sahifasi"""
    context = {
        'user': request.user,
        'orders_count': Order.objects.filter(user=request.user).count(),
        'wishlist_count': Wishlist.objects.filter(user=request.user).count(),
        'reviews_count': ProductReview.objects.filter(user=request.user).count(),
    }
    return render(request, 'app/accounts/profile.html', context)


@login_required
def profile_edit(request):
    """Profilni tahrirlash"""
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.email = request.POST.get('email', '')

        if request.FILES.get('avatar'):
            user.avatar = request.FILES['avatar']

        user.save()
        messages.success(request, 'Profil yangilandi')
        return redirect('app:profile')

    return render(request, 'app/accounts/profile_edit.html')


@login_required
def address_list(request):
    """Manzillar ro'yxati"""
    addresses = Address.objects.filter(user=request.user)
    return render(request, 'app/accounts/address_list.html', {'addresses': addresses})


@login_required
def address_add(request):
    """Manzil qo'shish"""
    if request.method == 'POST':
        Address.objects.create(
            user=request.user,
            title=request.POST.get('title'),
            region=request.POST.get('region'),
            district=request.POST.get('district'),
            street=request.POST.get('street'),
            apartment=request.POST.get('apartment', ''),
            is_default=request.POST.get('is_default') == 'on',
)
        messages.success(request, 'Manzil qo\'shildi')
        return redirect('app:address_list')

    context = {
        'regions': Region.objects.filter(is_active=True),
    }
    return render(request, 'app/accounts/address_form.html', context)


# ============================================================================
# REVIEWS - Sharhlar
# ============================================================================


@login_required
@require_POST
def add_review(request, product_id):
    """Sharh qo'shish"""
    product = get_object_or_404(Product, id=product_id)

    # Oldin sharh yozganmi tekshirish
    if ProductReview.objects.filter(user=request.user, product=product).exists():
        messages.warning(request, 'Siz allaqachon sharh yozgansiz')
        return redirect('app:product_detail', slug=product.slug)

    ProductReview.objects.create(
        product=product,
        user=request.user,
        rating=int(request.POST.get('rating', 5)),
        title=request.POST.get('title', ''),
        comment=request.POST.get('comment'),
        pros=request.POST.get('pros', ''),
        cons=request.POST.get('cons', ''),
    )

    messages.success(request, 'Sharhingiz moderatsiyadan keyin ko\'rinadi')
    return redirect('app:product_detail', slug=product.slug)



# ============================================================================
# SEARCH - Qidiruv
# ============================================================================



def search(request):
    """Qidiruv"""
    q = request.GET.get('q', '')

    if len(q) < 2:
        return render(request, 'app/search.html', {'query': q})

    products = Product.objects.filter(
        Q(name__icontains=q) |
        Q(description__icontains=q) |
        Q(sku__icontains=q) |
        Q(brand__name__icontains=q),
        is_active=True
    )[:50]

    courses = Course.objects.filter(
        Q(title__icontains=q) |
        Q(description__icontains=q),
        status='active'
    )[:10]

    context = {
        'query': q,
        'products': products,
        'courses': courses,
        'products_count': products.count(),
    }
    return render(request, 'app/search.html', context)


def search_autocomplete(request):
    """Qidiruv autocomplete (AJAX)"""
    q = request.GET.get('q', '')

    if len(q) < 2:
        return JsonResponse({'results': []})

    products = Product.objects.filter(
        name__icontains=q,
        is_active=True
    ).values('name', 'slug', 'price')[:10]

    return JsonResponse({'results': list(products)})



# ============================================================================
# COURSES - IT Kurslar
# ============================================================================



def course_list(request):
    """Kurslar ro'yxati"""
    courses = Course.objects.filter(status='active')

    category_slug = request.GET.get('category')
    level = request.GET.get('level')

    if category_slug:
        courses = courses.filter(category__slug=category_slug)

    if level:
        courses = courses.filter(level=level)

    context = {
        'courses': courses,
        'categories': CourseCategory.objects.filter(is_active=True),
    }
    return render(request, 'app/courses/course_list.html', context)


def course_detail(request, slug):
    """Kurs tafsilotlari"""
    course = get_object_or_404(Course, slug=slug)

    course.views_count += 1
    course.save(update_fields=['views_count'])

    context = {
        'course': course,
        'related_courses': Course.objects.filter(
            category=course.category,
            status='active'
        ).exclude(id=course.id)[:4],
    }
    return render(request, 'app/courses/course_detail.html', context)



# ============================================================================
# SERVICES - IT Xizmatlar
# ============================================================================



def service_list(request):
    """Xizmatlar ro'yxati"""
    services = Service.objects.filter(is_active=True)

    category_slug = request.GET.get('category')
    if category_slug:
        services = services.filter(category__slug=category_slug)

    context = {
        'services': services,
        'categories': ServiceCategory.objects.filter(is_active=True),
    }
    return render(request, 'app/services/service_list.html', context)


def service_detail(request, slug):
    """Xizmat tafsilotlari"""
    service = get_object_or_404(Service, slug=slug, is_active=True)

    context = {
        'service': service,
    }
    return render(request, 'app/services/service_detail.html', context)


@require_POST
def service_request_create(request, service_id):
    """Xizmat so'rovi yaratish"""
    service = get_object_or_404(Service, id=service_id)

    ServiceRequest.objects.create(
        service=service,
        user=request.user if request.user.is_authenticated else None,
        name=request.POST.get('name'),
        email=request.POST.get('email'),
        phone=request.POST.get('phone'),
        company=request.POST.get('company', ''),
        description=request.POST.get('description'),
        budget=request.POST.get('budget', ''),)

    messages.success(request, 'So\'rovingiz qabul qilindi. Tez orada bog\'lanamiz!')
    return redirect('app:service_detail', slug=service.slug)




# ============================================================================
# PAGES - Statik sahifalar
# ============================================================================



def page_detail(request, slug):
    """Statik sahifa"""
    page = get_object_or_404(Page, slug=slug, is_active=True)
    return render(request, 'app/pages/page_detail.html', {'page': page})


def contact(request):
    """Aloqa sahifasi"""
    if request.method == 'POST':
        ContactMessage.objects.create(
            name=request.POST.get('name'),
            email=request.POST.get('email'),
            phone=request.POST.get('phone', ''),
            subject=request.POST.get('subject'),
            message=request.POST.get('message'),
            ip_address=request.META.get('REMOTE_ADDR'),
        )
        messages.success(request, 'Xabaringiz yuborildi!')
        return redirect('app:contact')

    context = {
        'settings': get_site_settings(),
    }
    return render(request, 'app/pages/contact.html', context)


def about(request):
    """Biz haqimizda"""
    return render(request, 'app/pages/about.html', {'settings': get_site_settings()})


def faq_list(request):
    """TSS ro'yxati"""
    faqs = FAQ.objects.filter(is_active=True)
    return render(request, 'app/pages/faq.html', {'faqs': faqs})



# ============================================================================
# NEWSLETTER - Obuna
# ============================================================================



@require_POST
def newsletter_subscribe(request):
    """Yangiliklarga obuna (AJAX)"""
    email = request.POST.get('email')

    if Newsletter.objects.filter(email=email).exists():
        return JsonResponse({'success': False, 'message': 'Bu email allaqachon obuna bo\'lgan'})

    Newsletter.objects.create(email=email)
    return JsonResponse({'success': True, 'message': 'Obuna bo\'ldingiz!'})




# ============================================================================
# API - AJAX endpoints
# ============================================================================



def get_districts(request):
    """Viloyat tumanlarini olish (AJAX)"""
    region_id = request.GET.get('region_id')
    districts = District.objects.filter(region_id=region_id, is_active=True).values('id', 'name')
    return JsonResponse({'districts': list(districts)})


@login_required
def notifications_list(request):
    """Bildirishnomalar (AJAX)"""
    notifications = Notification.objects.filter(user=request.user)[:20]

    data = [{
        'id': n.id,
        'title': n.title,
        'message': n.message,
        'type': n.notification_type,
        'is_read': n.is_read,
        'created_at': n.created_at.isoformat(),
    } for n in notifications]

    return JsonResponse({'notifications': data})


@login_required
@require_POST
def notification_mark_read(request):
    """Bildirishnomani o'qilgan deb belgilash"""
    notification_id = request.POST.get('notification_id')

    if notification_id == 'all':
        Notification.objects.filter(user=request.user).update(is_read=True)
    else:
        Notification.objects.filter(id=notification_id, user=request.user).update(is_read=True)

    return JsonResponse({'success': True})


# ============================================================================
# ERROR HANDLERS
# ============================================================================

def handler404(request, exception):
    """404 sahifa"""
    return render(request, 'app/errors/404.html', status=404)


def handler500(request):
    """500 sahifa"""
    return render(request, 'app/errors/500.html', status=500)