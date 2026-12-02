from django.contrib import admin
from .models import UserProfile, Category, MenuItem, Order, OrderItem, KitchenFile, WishlistItem, Coupon, DishReview

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'avatar', 'created_at')
    list_filter = ('role', 'created_at')
    search_fields = ('user__username', 'user__email', 'phone')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'is_veg', 'is_available', 'preparation_time')
    list_filter = ('category', 'is_veg', 'is_available')
    search_fields = ('name', 'description')
    list_editable = ('price', 'is_available')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'customer_name', 'customer_phone', 'payment_method', 'status', 'total_amount', 'created_at')
    list_filter = ('payment_method', 'status', 'created_at')
    search_fields = ('order_number', 'customer_name', 'customer_phone')
    inlines = [OrderItemInline]


@admin.register(KitchenFile)
class KitchenFileAdmin(admin.ModelAdmin):
    list_display = ('title', 'file_type', 'uploaded_by', 'uploaded_at')
    list_filter = ('file_type', 'uploaded_at')
    search_fields = ('title', 'description')


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_percent', 'min_order_amount', 'is_first_order_only', 'is_active')
    list_filter = ('is_first_order_only', 'is_active')
    search_fields = ('code', 'description')


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'menu_item', 'created_at')


@admin.register(DishReview)
class DishReviewAdmin(admin.ModelAdmin):
    list_display = ('menu_item', 'user', 'rating', 'created_at')
    list_filter = ('rating',)
