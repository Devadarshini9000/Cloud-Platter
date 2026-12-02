from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal
import uuid

class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('customer', 'Customer'),
        ('admin', 'Admin / Kitchen Manager'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    avatar = models.ImageField(upload_to='profile_pics/', blank=True, null=True, help_text="User profile picture")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    is_veg = models.BooleanField(default=True, verbose_name="Vegetarian")
    preparation_time = models.PositiveIntegerField(default=15, help_text="Estimated minutes")
    image = models.ImageField(upload_to='menu_items/', blank=True, null=True)
    is_available = models.BooleanField(default=True, verbose_name="Available / In Stock")
    created_at = models.DateTimeField(auto_now_add=True)

    def average_rating(self):
        reviews = self.reviews.all()
        if not reviews.exists():
            return 0
        return round(sum(r.rating for r in reviews) / reviews.count(), 1)

    def review_count(self):
        return self.reviews.count()

    def __str__(self):
        return f"{self.name} - ₹{self.price} ({'Available' if self.is_available else 'Over / Out of Stock'})"


class Order(models.Model):
    PAYMENT_METHOD_CHOICES = (
        ('COD', 'Cash on Delivery'),
        ('UPI', 'UPI / QR Code Scan'),
        ('CARD', 'Credit / Debit Card'),
        ('NETBANKING', 'Net Banking'),
    )
    STATUS_CHOICES = (
        ('PENDING', 'Order Placed / Pending'),
        ('PREPARING', 'In Kitchen / Preparing'),
        ('READY', 'Ready for Dispatch'),
        ('DELIVERED', 'Delivered'),
        ('CANCELLED', 'Cancelled'),
    )
    REFUND_STATUS_CHOICES = (
        ('NONE', 'No Refund'),
        ('INITIATED', 'Refund Initiated (4-5 Days)'),
        ('PROCESSED', 'Refunded'),
    )

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    order_number = models.CharField(max_length=32, unique=True, editable=False)
    customer_name = models.CharField(max_length=100)
    customer_phone = models.CharField(max_length=15)
    delivery_address = models.TextField()
    special_instructions = models.TextField(blank=True, null=True)

    # Cost Breakdown
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    coupon_code = models.CharField(max_length=30, blank=True, null=True)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='COD')
    payment_status = models.CharField(max_length=20, default='PENDING')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    refund_status = models.CharField(max_length=20, choices=REFUND_STATUS_CHOICES, default='NONE')
    refund_destination = models.CharField(max_length=100, blank=True, null=True)
    refund_initiated_at = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"KS-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order #{self.order_number} by {self.customer.username} (₹{self.total_amount})"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.SET_NULL, null=True, blank=True)
    item_name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)

    def save(self, *args, **kwargs):
        self.subtotal = self.price * self.quantity
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.quantity}x {self.item_name} (₹{self.subtotal})"


class KitchenFile(models.Model):
    """
    Manage Files for Admin:
    Allows admin to upload, manage, read, and delete documents, invoices, safety audits, and reports.
    """
    FILE_TYPE_CHOICES = (
        ('audit', 'Food Safety & Hygiene Report'),
        ('invoice', 'Supplier & Kitchen Bill'),
        ('menu', 'Digital Menu Catalog / Brochure'),
        ('report', 'Daily Kitchen Operations Report'),
        ('other', 'General Document'),
    )
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_files')
    title = models.CharField(max_length=150)
    file_type = models.CharField(max_length=30, choices=FILE_TYPE_CHOICES, default='audit')
    file = models.FileField(upload_to='kitchen_files/', help_text="Upload document (PDF, Word, Excel, Image)")
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.get_file_type_display()})"


class WishlistItem(models.Model):
    """
    Wishlist / Favorites: Customers can save favorite dishes and view them later.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'menu_item')

    def __str__(self):
        return f"{self.user.username} -> {self.menu_item.name}"


class Coupon(models.Model):
    """
    Coupons & Discounts: Supports percentage discounts, minimum order amount, and first-order-only promos.
    """
    code = models.CharField(max_length=30, unique=True)
    description = models.CharField(max_length=150)
    discount_percent = models.PositiveIntegerField(help_text="Discount percentage (e.g. 30 for 30%)")
    min_order_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    is_first_order_only = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} ({self.discount_percent}% OFF)"


class DishReview(models.Model):
    """
    Ratings & Reviews: Customers can rate food items (1-5 stars) and submit reviews after ordering.
    """
    RATING_CHOICES = [(i, f"{i} Star{'s' if i > 1 else ''}") for i in range(1, 6)]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveIntegerField(choices=RATING_CHOICES, default=5)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'menu_item')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.menu_item.name} - {self.rating}★ by {self.user.username}"
