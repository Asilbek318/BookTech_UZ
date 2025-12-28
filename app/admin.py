from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import (
    # Accounts
    User, Address, OTPCode,
    # Products
    Category, Brand, Product, ProductImage, ProductVariant,
    ProductReview, Wishlist, RecentlyViewed,
    # Orders
    Cart, CartItem, Coupon, Order, OrderItem, OrderStatusHistory,
    # Payments
    PaymentMethod, Transaction, PaymeTransaction, ClickTransaction,
    UzumTransaction, BeepulTransaction,
    # Chatbot
    ChatSession, ChatMessage, FAQ, AIUsageLog,
    # Services
    CourseCategory, Course, CourseEnrollment,
    ServiceCategory, Service, ServiceRequest,
    # Core
    SiteSettings, Banner, Page, Newsletter, ContactMessage,
    Region, District, Notification,
)




# ============================================================================
# ACCOUNTS
# ============================================================================



@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'phone', 'email', 'is_verified', 'is_active', 'date_joined']
    list_filter = ['is_verified', 'is_active', 'is_staff', 'gender']
    search_fields = ['username', 'phone', 'email', 'first_name', 'last_name']
    ordering = ['-date_joined']

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Qo\'shimcha', {'fields': ('phone', 'avatar', 'birth_date', 'gender', 'is_verified')}),
    )


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'region', 'district', 'is_default']
    list_filter = ['region', 'is_default']
    search_fields = ['user__username', 'region', 'district', 'street']


@admin.register(OTPCode)
class OTPCodeAdmin(admin.ModelAdmin):
    list_display = ['phone', 'code', 'is_used', 'created_at', 'expires_at']
    list_filter = ['is_used']
    search_fields = ['phone']



# ============================================================================
# PRODUCTS
# ============================================================================


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'is_active', 'is_featured', 'order']
    list_filter = ['is_active', 'is_featured', 'parent']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['order', 'is_active', 'is_featured']


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'is_featured', 'order']
    list_filter = ['is_active', 'is_featured']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['order', 'is_active']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'brand', 'price_display', 'stock', 'status', 'is_featured', 'created_at']
    list_filter = ['status', 'is_active', 'is_featured', 'is_bestseller', 'category', 'brand']
    search_fields = ['name', 'sku', 'barcode']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['status', 'is_featured']
    readonly_fields = ['views_count', 'sales_count', 'created_at', 'updated_at']
    inlines = [ProductImageInline, ProductVariantInline]

    fieldsets = (
        ('Asosiy', {'fields': ('name', 'slug', 'sku', 'barcode', 'category', 'brand')}),
        ('Narxlar', {'fields': ('price', 'old_price', 'cost_price')}),
        ('Tavsif', {'fields': ('short_description', 'description', 'specifications')}),
        ('Ombor', {'fields': ('stock', 'low_stock_threshold', 'weight')}),
        ('Status', {'fields': ('status', 'is_active', 'is_featured', 'is_bestseller', 'is_new')}),
        ('SEO', {'fields': ('meta_title', 'meta_description'), 'classes': ('collapse',)}),
        ('Statistika',
         {'fields': ('views_count', 'sales_count', 'created_at', 'updated_at'), 'classes': ('collapse',)}),)


    def price_display(self, obj):
        if obj.old_price:
            return format_html(
                '<span style="text-decoration:line-through;color:#999">{}</span> <b>{}</b>',
                f"{obj.old_price:,.0f}",
                f"{obj.price:,.0f}"
            )
        return f"{obj.price:,.0f}"

    price_display.short_description = "Narx"


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'is_main', 'order']
    list_filter = ['is_main']


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ['product', 'name', 'sku', 'price', 'stock', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'sku', 'product__name']


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'is_approved', 'is_verified_purchase', 'created_at']
    list_filter = ['is_approved', 'is_verified_purchase', 'rating']
    search_fields = ['product__name', 'user__username', 'comment']
    list_editable = ['is_approved']


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'created_at']
    search_fields = ['user__username', 'product__name']


@admin.register(RecentlyViewed)
class RecentlyViewedAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'viewed_at']




# ============================================================================
# ORDERS
# ============================================================================




class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['unit_price', 'total_price']


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'session_key', 'total_items', 'total', 'updated_at']
    search_fields = ['user__username', 'session_key']
    inlines = [CartItemInline]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'product_sku', 'unit_price', 'quantity', 'total_price']


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ['status', 'note', 'created_by', 'created_at']


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_type', 'discount_value', 'usage_limit', 'used_count', 'is_active', 'valid_until']
    list_filter = ['discount_type', 'is_active']
    search_fields = ['code']
    list_editable = ['is_active']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'customer_name', 'customer_phone', 'total_display', 'status', 'payment_status',
                    'created_at']
    list_filter = ['status', 'payment_status', 'delivery_type', 'created_at']
    search_fields = ['order_number', 'customer_name', 'customer_phone', 'customer_email']
    readonly_fields = ['order_number', 'created_at', 'updated_at', 'ip_address']
    inlines = [OrderItemInline, OrderStatusHistoryInline]

    fieldsets = (
        ('Buyurtma', {'fields': ('order_number', 'user', 'status', 'payment_status')}),
        ('Xaridor', {'fields': ('customer_name', 'customer_email', 'customer_phone')}),
        ('Manzil', {'fields': ('shipping_region', 'shipping_district', 'shipping_address', 'delivery_type')}),
        ('Summalar', {'fields': ('subtotal', 'discount_amount', 'shipping_cost', 'total', 'coupon')}),
        ('Izohlar', {'fields': ('customer_note', 'admin_note', 'tracking_number')}),
        ('Tizim', {'fields': ('ip_address', 'created_at', 'updated_at'), 'classes': ('collapse',)}),)


    def total_display(self, obj):
        return f"{obj.total:,.0f} so'm"

    total_display.short_description = "Jami"

    actions = ['mark_confirmed', 'mark_shipped', 'mark_delivered']

    def mark_confirmed(self, request, queryset):
        queryset.update(status='confirmed')

    mark_confirmed.short_description = "Tasdiqlangan deb belgilash"

    def mark_shipped(self, request, queryset):
        queryset.update(status='shipped')

    mark_shipped.short_description = "Jo'natilgan deb belgilash"

    def mark_delivered(self, request, queryset):
        queryset.update(status='delivered')

    mark_delivered.short_description = "Yetkazilgan deb belgilash"





# ============================================================================
# PAYMENTS
# ============================================================================




@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ['name', 'provider', 'is_active', 'commission_percent', 'order']
    list_filter = ['is_active', 'provider']
    list_editable = ['is_active', 'order']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'order', 'payment_method', 'amount_display', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['transaction_id', 'order__order_number', 'provider_transaction_id']
    readonly_fields = ['transaction_id', 'created_at', 'updated_at', 'completed_at']

    def amount_display(self, obj):
        return f"{obj.amount:,.0f} so'm"

    amount_display.short_description = "Summa"


@admin.register(PaymeTransaction)
class PaymeTransactionAdmin(admin.ModelAdmin):
    list_display = ['payme_id', 'transaction', 'state', 'create_time']
    list_filter = ['state']
    search_fields = ['payme_id']


@admin.register(ClickTransaction)
class ClickTransactionAdmin(admin.ModelAdmin):
    list_display = ['click_trans_id', 'transaction', 'status']
    list_filter = ['status']
    search_fields = ['click_trans_id']


@admin.register(UzumTransaction)
class UzumTransactionAdmin(admin.ModelAdmin):
    list_display = ['uzum_id', 'transaction', 'status']
    list_filter = ['status']
    search_fields = ['uzum_id']


@admin.register(BeepulTransaction)
class BeepulTransactionAdmin(admin.ModelAdmin):
    list_display = ['beepul_id', 'transaction', 'status']
    list_filter = ['status']
    search_fields = ['beepul_id']



# ============================================================================
# CHATBOT
# ============================================================================



class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ['role', 'content', 'tokens_used', 'created_at']


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ['session_id', 'user', 'status', 'total_tokens', 'created_at', 'updated_at']
    list_filter = ['status', 'created_at']
    search_fields = ['session_id', 'user__username']
    inlines = [ChatMessageInline]


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ['session', 'role', 'short_content', 'message_type', 'tokens_used', 'created_at']
    list_filter = ['role', 'message_type']
    search_fields = ['content']

    def short_content(self, obj):
        return obj.content[:50] + "..." if len(obj.content) > 50 else obj.content

    short_content.short_description = "Mazmun"


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ['question', 'category', 'views_count', 'helpful_count', 'is_active', 'order']
    list_filter = ['is_active', 'category']
    search_fields = ['question', 'answer', 'keywords']
    list_editable = ['is_active', 'order']


@admin.register(AIUsageLog)
class AIUsageLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'model_used', 'total_tokens', 'cost', 'is_successful', 'created_at']
    list_filter = ['model_used', 'is_successful', 'created_at']
    search_fields = ['user__username']




# ============================================================================
# SERVICES (IT Kurslar va Xizmatlar)
# ============================================================================




@admin.register(CourseCategory)
class CourseCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'order']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_active', 'order']


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'price_display', 'level', 'format', 'status', 'students_count', 'is_featured']
    list_filter = ['status', 'level', 'format', 'is_featured', 'category']
    search_fields = ['title', 'instructor_name']
    prepopulated_fields = {'slug': ('title',)}
    list_editable = ['status', 'is_featured']

    fieldsets = (
        ('Asosiy', {'fields': ('title', 'slug', 'category', 'status')}),
        ('Tavsif', {'fields': ('short_description', 'description', 'what_you_learn', 'requirements')}),
        ('Media', {'fields': ('thumbnail', 'preview_video')}),
        ('Narx', {'fields': ('price', 'old_price')}),
        ('Tafsilotlar',
         {'fields': ('level', 'format', 'duration_hours', 'lessons_count', 'language', 'has_certificate')}),
        ('O\'qituvchi', {'fields': ('instructor_name', 'instructor_bio', 'instructor_photo')}),
        ('Status', {'fields': ('is_featured', 'is_bestseller', 'start_date')}),
    )

    def price_display(self, obj):
        return f"{obj.price:,.0f} so'm"

    price_display.short_description = "Narx"


@admin.register(CourseEnrollment)
class CourseEnrollmentAdmin(admin.ModelAdmin):
    list_display = ['enrollment_id', 'course', 'user', 'status', 'progress', 'paid_amount', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['enrollment_id', 'user__username', 'course__title']


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'order']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_active', 'order']


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'pricing_type', 'price', 'is_active', 'is_featured', 'orders_count']
    list_filter = ['is_active', 'is_featured', 'pricing_type', 'category']
    search_fields = ['title']
    prepopulated_fields = {'slug': ('title',)}
    list_editable = ['is_active', 'is_featured']


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ['request_id', 'service', 'name', 'phone', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['request_id', 'name', 'phone', 'email']
    list_editable = ['status']





# ============================================================================
# CORE (Sayt sozlamalari)
# ============================================================================





@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Asosiy', {'fields': ('site_name', 'site_tagline', 'site_description', 'logo', 'favicon')}),
        ('Aloqa', {'fields': ('email', 'phone', 'phone_secondary', 'address', 'working_hours')}),
        ('Ijtimoiy tarmoqlar', {'fields': ('telegram', 'instagram', 'facebook', 'youtube')}),
        ('Yetkazib berish', {'fields': ('free_shipping_threshold', 'default_shipping_cost', 'express_shipping_cost')}),
        ('SEO', {'fields': ('meta_title', 'meta_description', 'google_analytics', 'yandex_metrika')}),
        ('API',
         {'fields': ('payme_merchant_id', 'click_merchant_id', 'click_service_id', 'openai_model', 'chatbot_enabled')}),
        ('Texnik', {'fields': ('maintenance_mode', 'maintenance_message')}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'position', 'is_active', 'order', 'clicks_count', 'views_count']
    list_filter = ['position', 'is_active']
    search_fields = ['title']
    list_editable = ['is_active', 'order']


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ['title', 'slug', 'is_active', 'show_in_footer', 'order']
    list_filter = ['is_active', 'show_in_footer']
    prepopulated_fields = {'slug': ('title',)}
    list_editable = ['is_active', 'show_in_footer', 'order']


@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    list_display = ['email', 'name', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['email', 'name']

    actions = ['export_emails']

    def export_emails(self, request, queryset):
        emails = list(queryset.values_list('email', flat=True))
        self.message_user(request, f"{len(emails)} ta email: {', '.join(emails)}")

    export_emails.short_description = "Emaillarni eksport qilish"


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'subject', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['name', 'email', 'subject', 'message']
    list_editable = ['status']
    readonly_fields = ['name', 'email', 'phone', 'subject', 'message', 'ip_address', 'created_at']


class DistrictInline(admin.TabularInline):
    model = District
    extra = 1


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'shipping_cost', 'is_active', 'order']
    list_filter = ['is_active']
    search_fields = ['name', 'code']
    list_editable = ['shipping_cost', 'is_active', 'order']
    inlines = [DistrictInline]


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ['name', 'region', 'is_active']
    list_filter = ['region', 'is_active']
    search_fields = ['name']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['user__username', 'title', 'message']





# ============================================================================
# Admin site sozlamalari
# ============================================================================





admin.site.site_header = "🛒 BookTech.uz Admin Paneli"
admin.site.site_title = "BookTech.uz"
admin.site.index_title = "Boshqaruv Paneli"

