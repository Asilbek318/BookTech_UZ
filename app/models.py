from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from django.utils.text import slugify
from django.conf import settings
import uuid



# ============================================================================
# ACCOUNTS - Foydalanuvchilar
# ============================================================================



class User(AbstractUser):
    """Foydalanuvchi modeli"""

    phone_regex = RegexValidator(
        regex=r'^\+998[0-9]{9}$',
        message="Telefon raqam formati: +998901234567")


    phone = models.CharField(max_length=13, validators=[phone_regex], unique=True, verbose_name="Telefon")
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name="Rasm")
    birth_date = models.DateField(blank=True, null=True, verbose_name="Tug'ilgan sana")
    gender = models.CharField(max_length=10, choices=[('male', 'Erkak'), ('female', 'Ayol')], blank=True)
    is_verified = models.BooleanField(default=False, verbose_name="Tasdiqlangan")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"

    def __str__(self):
        return f"{self.get_full_name() or self.username}"


class Address(models.Model):

    """Foydalanuvchi manzillari"""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    title = models.CharField(max_length=100, verbose_name="Manzil nomi")
    region = models.CharField(max_length=100, verbose_name="Viloyat")
    district = models.CharField(max_length=100, verbose_name="Tuman")
    street = models.CharField(max_length=255, verbose_name="Ko'cha, uy")
    apartment = models.CharField(max_length=50, blank=True)
    is_default = models.BooleanField(default=False, verbose_name="Asosiy")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Manzil"
        verbose_name_plural = "Manzillar"

    def __str__(self):
        return f"{self.user.username} - {self.title}"


class OTPCode(models.Model):

    """SMS tasdiqlash kodlari"""

    phone = models.CharField(max_length=13)
    code = models.CharField(max_length=6)
    is_used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        verbose_name = "OTP Kod"
        verbose_name_plural = "OTP Kodlar"



# ============================================================================
# PRODUCTS - Mahsulotlar
# ============================================================================



class Category(models.Model):
    """Kategoriyalar"""

    name = models.CharField(max_length=200, verbose_name="Kategoriya nomi")
    slug = models.SlugField(max_length=200, unique=True)
    icon = models.CharField(max_length=100, blank=True, verbose_name="Ikonka")
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False, verbose_name="Tanlangan")
    order = models.PositiveIntegerField(default=0)
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @property
    def products_count(self):
        """Kategoriya va bolalar kategoriyalaridagi mahsulotlar soni"""
        count = self.products.filter(is_active=True).count()
        # Bolalar kategoriyalaridagi mahsulotlarni ham qo'shish
        for child in self.children.filter(is_active=True):
            count += child.products.filter(is_active=True).count()
        return count


class Brand(models.Model):

    """Brendlar"""

    name = models.CharField(max_length=200, verbose_name="Brend nomi")
    slug = models.SlugField(max_length=200, unique=True)
    logo = models.ImageField(upload_to='brands/', blank=True, null=True)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Brend"
        verbose_name_plural = "Brendlar"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):

    """Mahsulotlar"""

    STATUS_CHOICES = [
        ('draft', 'Qoralama'),
        ('active', 'Faol'),
        ('out_of_stock', 'Tugagan'),
        ('discontinued', 'To\'xtatilgan'),
    ]

    # Asosiy
    name = models.CharField(max_length=500, verbose_name="Mahsulot nomi")
    slug = models.SlugField(max_length=500, unique=True)
    sku = models.CharField(max_length=50, unique=True, verbose_name="SKU")
    barcode = models.CharField(max_length=50, blank=True)

    # Bog'lanishlar
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')

    # Narxlar
    price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Narx")
    old_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Eski narx")
    cost_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Tannarx")

    # Tavsif
    short_description = models.TextField(blank=True, verbose_name="Qisqa tavsif")
    description = models.TextField(blank=True, verbose_name="To'liq tavsif")
    specifications = models.JSONField(default=dict, blank=True, verbose_name="Xususiyatlar")

    # Ombor
    stock = models.PositiveIntegerField(default=0, verbose_name="Ombordagi soni")
    low_stock_threshold = models.PositiveIntegerField(default=5)

    # O'lchamlar
    weight = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Og'irlik (kg)")

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False, verbose_name="Tavsiya etilgan")
    is_bestseller = models.BooleanField(default=False, verbose_name="Eng ko'p sotilgan")
    is_new = models.BooleanField(default=True, verbose_name="Yangi")

    # Statistika
    views_count = models.PositiveIntegerField(default=0)
    sales_count = models.PositiveIntegerField(default=0)

    # SEO
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        if not self.sku:
            self.sku = f"PRD-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    @property
    def discount_percent(self):
        if self.old_price and self.old_price > self.price:
            return int(((self.old_price - self.price) / self.old_price) * 100)
        return 0

    @property
    def is_in_stock(self):
        return self.stock > 0

    @property
    def main_image(self):
        return self.images.filter(is_main=True).first() or self.images.first()

    @property
    def average_rating(self):
        reviews = self.reviews.filter(is_approved=True)
        if reviews.exists():
            return round(reviews.aggregate(models.Avg('rating'))['rating__avg'], 1)
        return 0


class ProductImage(models.Model):
    """Mahsulot rasmlari"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/%Y/%m/')
    alt_text = models.CharField(max_length=200, blank=True)
    is_main = models.BooleanField(default=False, verbose_name="Asosiy")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Mahsulot rasmi"
        verbose_name_plural = "Mahsulot rasmlari"
        ordering = ['order', '-is_main']


class ProductVariant(models.Model):
    """Mahsulot variantlari (rang, o'lcham)"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name = models.CharField(max_length=200, verbose_name="Variant nomi")
    sku = models.CharField(max_length=50, unique=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    stock = models.PositiveIntegerField(default=0)
    color = models.CharField(max_length=50, blank=True, verbose_name="Rang")
    color_code = models.CharField(max_length=7, blank=True, help_text="HEX: #FF0000")
    size = models.CharField(max_length=50, blank=True, verbose_name="O'lcham")
    image = models.ImageField(upload_to='products/variants/', blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Variant"
        verbose_name_plural = "Variantlar"

    def __str__(self):
        return f"{self.product.name} - {self.name}"


class ProductReview(models.Model):
    """Mahsulot sharhlari"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    title = models.CharField(max_length=200, blank=True)
    comment = models.TextField(verbose_name="Sharh")
    pros = models.TextField(blank=True, verbose_name="Afzalliklari")
    cons = models.TextField(blank=True, verbose_name="Kamchiliklari")
    is_approved = models.BooleanField(default=False)
    is_verified_purchase = models.BooleanField(default=False)
    helpful_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sharh"
        verbose_name_plural = "Sharhlar"
        ordering = ['-created_at']
        unique_together = ['product', 'user']


class Wishlist(models.Model):
    """Sevimlilar"""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wishlist')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sevimli"
        verbose_name_plural = "Sevimlilar"
        unique_together = ['user', 'product']


class RecentlyViewed(models.Model):
    """Ko'rilgan mahsulotlar"""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recently_viewed')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ko'rilgan"
        verbose_name_plural = "Ko'rilganlar"
        ordering = ['-viewed_at']
        unique_together = ['user', 'product']


# ============================================================================
# ORDERS - Buyurtmalar va Savatcha
# ============================================================================

class Cart(models.Model):
    """Savatcha"""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
                                related_name='cart')
    session_key = models.CharField(max_length=40, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Savatcha"
        verbose_name_plural = "Savatchalar"

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def total(self):
        return sum(item.total_price for item in self.items.all())

    def clear(self):
        self.items.all().delete()


class CartItem(models.Model):
    """Savatcha elementi"""

    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    variant = models.ForeignKey(ProductVariant, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Savatcha elementi"
        verbose_name_plural = "Savatcha elementlari"
        unique_together = ['cart', 'product', 'variant']

    @property
    def unit_price(self):
        if self.variant and self.variant.price:
            return self.variant.price
        return self.product.price

    @property
    def total_price(self):
        return self.unit_price * self.quantity


class Coupon(models.Model):
    """Kuponlar"""

    DISCOUNT_TYPE = [('percentage', 'Foiz'), ('fixed', 'Belgilangan')]

    code = models.CharField(max_length=50, unique=True, verbose_name="Kupon kodi")
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE, default='percentage')
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)
    min_order_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    max_discount_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    used_count = models.PositiveIntegerField(default=0)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Kupon"
        verbose_name_plural = "Kuponlar"

    def __str__(self):
        return self.code


class Order(models.Model):
    """Buyurtmalar"""

    STATUS_CHOICES = [
        ('pending', 'Kutilmoqda'),
        ('confirmed', 'Tasdiqlangan'),
        ('processing', 'Tayyorlanmoqda'),
        ('shipped', 'Jo\'natilgan'),
        ('delivered', 'Yetkazilgan'),
        ('cancelled', 'Bekor qilingan'),
        ('refunded', 'Qaytarilgan'),
    ]

    PAYMENT_STATUS = [
        ('pending', 'Kutilmoqda'),
        ('paid', 'To\'langan'),
        ('failed', 'Muvaffaqiyatsiz'),
        ('refunded', 'Qaytarilgan'),
    ]

    DELIVERY_TYPE = [
        ('pickup', 'O\'zim olaman'),
        ('delivery', 'Yetkazib berish'),
        ('express', 'Tezkor yetkazish'),
    ]

    order_number = models.CharField(max_length=50, unique=True, verbose_name="Buyurtma raqami")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='orders')

    # Xaridor
    customer_name = models.CharField(max_length=200, verbose_name="Xaridor ismi")
    customer_email = models.EmailField(blank=True)
    customer_phone = models.CharField(max_length=20, verbose_name="Telefon")

    # Manzil
    shipping_address = models.TextField(verbose_name="Manzil")
    shipping_region = models.CharField(max_length=100, verbose_name="Viloyat")
    shipping_district = models.CharField(max_length=100, verbose_name="Tuman")

    # Summalar
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    shipping_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Jami")

    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    delivery_type = models.CharField(max_length=20, choices=DELIVERY_TYPE, default='delivery')

    customer_note = models.TextField(blank=True, verbose_name="Xaridor izohi")
    admin_note = models.TextField(blank=True, verbose_name="Admin izohi")
    tracking_number = models.CharField(max_length=100, blank=True)

    ip_address = models.GenericIPAddressField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Buyurtma"
        verbose_name_plural = "Buyurtmalar"
        ordering = ['-created_at']

    def __str__(self):
        return f"#{self.order_number}"

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"ORD-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    """Buyurtma elementi"""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    variant = models.ForeignKey(ProductVariant, on_delete=models.SET_NULL, null=True, blank=True)

    product_name = models.CharField(max_length=500)
    product_sku = models.CharField(max_length=50)
    product_image = models.URLField(blank=True)

    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField()
    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = "Buyurtma elementi"
        verbose_name_plural = "Buyurtma elementlari"


class OrderStatusHistory(models.Model):
    """Buyurtma tarixi"""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='status_history')
    status = models.CharField(max_length=20, choices=Order.STATUS_CHOICES)
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


# ============================================================================
# PAYMENTS - To'lov tizimlari
# ============================================================================

class PaymentMethod(models.Model):
    """To'lov usullari"""

    PROVIDERS = [
        ('payme', 'PayMe'),
        ('click', 'Click'),
        ('uzum', 'Uzum Bank'),
        ('beepul', 'Beepul'),
        ('cash', 'Naqd'),
    ]

    name = models.CharField(max_length=100)
    provider = models.CharField(max_length=20, choices=PROVIDERS, unique=True)
    logo = models.ImageField(upload_to='payment_methods/', blank=True, null=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    commission_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "To'lov usuli"
        verbose_name_plural = "To'lov usullari"
        ordering = ['order']

    def __str__(self):
        return self.name


class Transaction(models.Model):

    """Tranzaksiyalar"""


    STATUS_CHOICES = [
        ('pending', 'Kutilmoqda'),
        ('processing', 'Jarayonda'),
        ('completed', 'Yakunlangan'),
        ('failed', 'Muvaffaqiyatsiz'),
        ('cancelled', 'Bekor qilingan'),
        ('refunded', 'Qaytarilgan'),
    ]

    transaction_id = models.CharField(max_length=100, unique=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='transactions')
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.SET_NULL, null=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    commission = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    provider_transaction_id = models.CharField(max_length=100, blank=True)
    provider_response = models.JSONField(default=dict, blank=True)

    error_code = models.CharField(max_length=50, blank=True)
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Tranzaksiya"
        verbose_name_plural = "Tranzaksiyalar"
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
        super().save(*args, **kwargs)


class PaymeTransaction(models.Model):


    """PayMe tranzaksiyalari"""


    STATE_CHOICES = [(1, 'Kutilmoqda'), (2, 'Yakunlangan'), (-1, 'Bekor qilingan'), (-2, 'Qaytarilgan')]

    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE, related_name='payme')
    payme_id = models.CharField(max_length=100, unique=True)
    state = models.IntegerField(choices=STATE_CHOICES, default=1)
    create_time = models.BigIntegerField(default=0)
    perform_time = models.BigIntegerField(default=0)
    cancel_time = models.BigIntegerField(default=0)
    reason = models.IntegerField(null=True, blank=True)

    class Meta:
        verbose_name = "PayMe tranzaksiya"
        verbose_name_plural = "PayMe tranzaksiyalar"


class ClickTransaction(models.Model):


    """Click tranzaksiyalari"""


    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE, related_name='click')
    click_trans_id = models.CharField(max_length=100, unique=True)
    click_paydoc_id = models.CharField(max_length=100)
    service_id = models.CharField(max_length=100)
    merchant_trans_id = models.CharField(max_length=100)
    status = models.IntegerField(default=0)
    sign_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Click tranzaksiya"
        verbose_name_plural = "Click tranzaksiyalar"


class UzumTransaction(models.Model):


    """Uzum Bank tranzaksiyalari"""


    STATUS = [('CREATED', 'Yaratilgan'), ('PROCESSING', 'Jarayonda'), ('COMPLETED', 'Yakunlangan'),
              ('FAILED', 'Muvaffaqiyatsiz')]

    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE, related_name='uzum')
    uzum_id = models.CharField(max_length=100, unique=True)
    service_id = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS, default='CREATED')
    payment_url = models.URLField(blank=True)

    class Meta:
        verbose_name = "Uzum tranzaksiya"
        verbose_name_plural = "Uzum tranzaksiyalar"


class BeepulTransaction(models.Model):


    """Beepul tranzaksiyalari"""


    STATUS = [('pending', 'Kutilmoqda'), ('success', 'Muvaffaqiyatli'), ('failed', 'Muvaffaqiyatsiz')]

    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE, related_name='beepul')
    beepul_id = models.CharField(max_length=100, unique=True)
    service_id = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS, default='pending')
    payment_url = models.URLField(blank=True)

    class Meta:
        verbose_name = "Beepul tranzaksiya"
        verbose_name_plural = "Beepul tranzaksiyalar"



# ============================================================================
# CHATBOT - ChatGPT integratsiya
# ============================================================================



class ChatSession(models.Model):


    """Chat sessiyalar"""

    session_id = models.CharField(max_length=50, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
                             related_name='chat_sessions')
    guest_id = models.CharField(max_length=50, blank=True)
    title = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=[('active', 'Faol'), ('closed', 'Yopilgan')], default='active')
    context = models.JSONField(default=dict, blank=True)
    total_tokens = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Chat sessiya"
        verbose_name_plural = "Chat sessiyalar"
        ordering = ['-updated_at']

    def save(self, *args, **kwargs):
        if not self.session_id:
            self.session_id = f"CHAT-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


class ChatMessage(models.Model):


    """Chat xabarlari"""

    ROLE_CHOICES = [('user', 'Foydalanuvchi'), ('assistant', 'Yordamchi'), ('system', 'Tizim')]
    TYPE_CHOICES = [('text', 'Matn'), ('product_recommendation', 'Tavsiya'), ('order_status', 'Buyurtma')]

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    message_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='text')
    recommended_products = models.ManyToManyField(Product, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    tokens_used = models.PositiveIntegerField(default=0)
    response_time = models.FloatField(null=True, blank=True)
    is_helpful = models.BooleanField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Chat xabar"
        verbose_name_plural = "Chat xabarlar"
        ordering = ['created_at']


class FAQ(models.Model):


    """Tez-tez so'raladigan savollar"""

    question = models.CharField(max_length=500, verbose_name="Savol")
    answer = models.TextField(verbose_name="Javob")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    keywords = models.TextField(blank=True)
    views_count = models.PositiveIntegerField(default=0)
    helpful_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "TSS"
        verbose_name_plural = "Tez-tez so'raladigan savollar"
        ordering = ['order', '-views_count']


class AIUsageLog(models.Model):

    """AI foydalanish loglari"""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, null=True, blank=True)
    model_used = models.CharField(max_length=50, default='gpt-3.5-turbo')
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    cost = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    response_time = models.FloatField(null=True, blank=True)
    is_successful = models.BooleanField(default=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "AI log"
        verbose_name_plural = "AI loglar"
        ordering = ['-created_at']


# ============================================================================
# SERVICES - IT Kurslar va Xizmatlar
# ============================================================================


class CourseCategory(models.Model):

    """Kurs kategoriyalari"""

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    icon = models.CharField(max_length=100, blank=True)
    image = models.ImageField(upload_to='courses/categories/', blank=True, null=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Kurs kategoriyasi"
        verbose_name_plural = "Kurs kategoriyalari"
        ordering = ['order']

    def __str__(self):
        return self.name


class Course(models.Model):

    """IT Kurslar"""

    LEVEL = [('beginner', 'Boshlang\'ich'), ('intermediate', 'O\'rta'), ('advanced', 'Yuqori')]
    FORMAT = [('online', 'Online'), ('offline', 'Offline'), ('hybrid', 'Aralash')]
    STATUS = [('draft', 'Qoralama'), ('active', 'Faol'), ('upcoming', 'Tez kunda')]

    title = models.CharField(max_length=300, verbose_name="Kurs nomi")
    slug = models.SlugField(max_length=300, unique=True)
    category = models.ForeignKey(CourseCategory, on_delete=models.SET_NULL, null=True, related_name='courses')

    short_description = models.TextField(blank=True)
    description = models.TextField()
    what_you_learn = models.JSONField(default=list)
    requirements = models.JSONField(default=list)

    thumbnail = models.ImageField(upload_to='courses/thumbnails/')
    preview_video = models.URLField(blank=True)

    price = models.DecimalField(max_digits=12, decimal_places=2)
    old_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    level = models.CharField(max_length=20, choices=LEVEL, default='beginner')
    format = models.CharField(max_length=20, choices=FORMAT, default='online')
    duration_hours = models.PositiveIntegerField(default=0)
    lessons_count = models.PositiveIntegerField(default=0)
    language = models.CharField(max_length=50, default='O\'zbek')

    instructor_name = models.CharField(max_length=200)
    instructor_bio = models.TextField(blank=True)
    instructor_photo = models.ImageField(upload_to='courses/instructors/', blank=True, null=True)

    status = models.CharField(max_length=20, choices=STATUS, default='active')
    is_featured = models.BooleanField(default=False)
    is_bestseller = models.BooleanField(default=False)
    has_certificate = models.BooleanField(default=True)

    students_count = models.PositiveIntegerField(default=0)
    views_count = models.PositiveIntegerField(default=0)

    start_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Kurs"
        verbose_name_plural = "Kurslar"
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class CourseEnrollment(models.Model):

    """Kursga yozilish"""

    STATUS = [('pending', 'Kutilmoqda'), ('active', 'Faol'), ('completed', 'Yakunlangan')]

    enrollment_id = models.CharField(max_length=50, unique=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='enrollments')
    status = models.CharField(max_length=20, choices=STATUS, default='pending')
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2)
    progress = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Kursga yozilish"
        verbose_name_plural = "Kursga yozilishlar"
        unique_together = ['course', 'user']

    def save(self, *args, **kwargs):
        if not self.enrollment_id:
            self.enrollment_id = f"ENR-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


class ServiceCategory(models.Model):

    """Xizmat kategoriyalari"""

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    icon = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Xizmat kategoriyasi"
        verbose_name_plural = "Xizmat kategoriyalari"
        ordering = ['order']

    def __str__(self):
        return self.name


class Service(models.Model):

    """IT Xizmatlar"""

    PRICING = [('fixed', 'Belgilangan'), ('hourly', 'Soatlik'), ('project', 'Loyihaga qarab'), ('contact', 'Murojaat')]

    title = models.CharField(max_length=300, verbose_name="Xizmat nomi")
    slug = models.SlugField(max_length=300, unique=True)
    category = models.ForeignKey(ServiceCategory, on_delete=models.SET_NULL, null=True, related_name='services')

    short_description = models.TextField(blank=True)
    description = models.TextField()
    features = models.JSONField(default=list)

    image = models.ImageField(upload_to='services/')

    pricing_type = models.CharField(max_length=20, choices=PRICING, default='fixed')
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    price_from = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    orders_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Xizmat"
        verbose_name_plural = "Xizmatlar"
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class ServiceRequest(models.Model):

    """Xizmat so'rovlari"""

    STATUS = [('new', 'Yangi'), ('contacted', 'Bog\'lanildi'), ('in_progress', 'Jarayonda'),
              ('completed', 'Yakunlangan')]

    request_id = models.CharField(max_length=50, unique=True)
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, related_name='requests')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    company = models.CharField(max_length=200, blank=True)

    description = models.TextField()
    budget = models.CharField(max_length=100, blank=True)
    deadline = models.CharField(max_length=100, blank=True)

    status = models.CharField(max_length=20, choices=STATUS, default='new')
    admin_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Xizmat so'rovi"
        verbose_name_plural = "Xizmat so'rovlari"
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.request_id:
            self.request_id = f"SRV-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)



# ============================================================================
# CORE - Sayt sozlamalari
# ============================================================================


class SiteSettings(models.Model):

    """Sayt sozlamalari (singleton)"""

    site_name = models.CharField(max_length=200, default="TechStore")
    site_tagline = models.CharField(max_length=300, blank=True)
    site_description = models.TextField(blank=True)
    logo = models.ImageField(upload_to='settings/', blank=True, null=True)
    favicon = models.ImageField(upload_to='settings/', blank=True, null=True)

    # Aloqa

    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    phone_secondary = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    working_hours = models.CharField(max_length=100, blank=True)

    # Ijtimoiy tarmoqlar

    telegram = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    facebook = models.URLField(blank=True)
    youtube = models.URLField(blank=True)

    # Yetkazib berish

    free_shipping_threshold = models.DecimalField(max_digits=12, decimal_places=2, default=500000)
    default_shipping_cost = models.DecimalField(max_digits=12, decimal_places=2, default=25000)
    express_shipping_cost = models.DecimalField(max_digits=12, decimal_places=2, default=50000)

    # SEO

    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)
    google_analytics = models.CharField(max_length=50, blank=True)
    yandex_metrika = models.CharField(max_length=50, blank=True)

    # API

    payme_merchant_id = models.CharField(max_length=100, blank=True)
    click_merchant_id = models.CharField(max_length=100, blank=True)
    click_service_id = models.CharField(max_length=100, blank=True)
    openai_model = models.CharField(max_length=50, default='gpt-3.5-turbo')
    chatbot_enabled = models.BooleanField(default=True)

    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.TextField(blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Sayt sozlamalari"
        verbose_name_plural = "Sayt sozlamalari"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Banner(models.Model):

    """Bannerlar"""

    POSITION = [('hero', 'Asosiy'), ('sidebar', 'Yon panel'), ('category', 'Kategoriya'), ('popup', 'Popup')]

    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    image = models.ImageField(upload_to='banners/')
    image_mobile = models.ImageField(upload_to='banners/mobile/', blank=True, null=True)
    url = models.URLField(blank=True)
    button_text = models.CharField(max_length=50, blank=True)
    position = models.CharField(max_length=20, choices=POSITION, default='hero')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    start_date = models.DateTimeField(null=True, blank=True)
    end_date = models.DateTimeField(null=True, blank=True)
    clicks_count = models.PositiveIntegerField(default=0)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Banner"
        verbose_name_plural = "Bannerlar"
        ordering = ['order', '-created_at']


class Page(models.Model):

    """Statik sahifalar"""

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    content = models.TextField()
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    show_in_footer = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Sahifa"
        verbose_name_plural = "Sahifalar"
        ordering = ['order']


class Newsletter(models.Model):

    """Yangiliklar obunasi"""

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Obuna"
        verbose_name_plural = "Obunalar"


class ContactMessage(models.Model):

    """Aloqa xabarlari"""

    STATUS = [('new', 'Yangi'), ('read', 'O\'qilgan'), ('replied', 'Javob berilgan'), ('closed', 'Yopilgan')]

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default='new')
    admin_note = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Xabar"
        verbose_name_plural = "Xabarlar"
        ordering = ['-created_at']


class Region(models.Model):

    """Viloyatlar"""

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, unique=True)
    shipping_cost = models.DecimalField(max_digits=12, decimal_places=2, default=25000)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Viloyat"
        verbose_name_plural = "Viloyatlar"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class District(models.Model):

    """Tumanlar"""

    region = models.ForeignKey(Region, on_delete=models.CASCADE, related_name='districts')
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Tuman"
        verbose_name_plural = "Tumanlar"
        ordering = ['name']

    def __str__(self):
        return f"{self.region.name} - {self.name}"


class Notification(models.Model):

    """Bildirishnomalar"""

    TYPE = [('order', 'Buyurtma'), ('payment', 'To\'lov'), ('promotion', 'Aksiya'), ('system', 'Tizim')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=TYPE, default='system')
    url = models.URLField(blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Bildirishnoma"
        verbose_name_plural = "Bildirishnomalar"
        ordering = ['-created_at']

