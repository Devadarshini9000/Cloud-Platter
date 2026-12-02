from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.db.models import Sum, Count, Q
from django.utils import timezone
from decimal import Decimal
import datetime

from .models import UserProfile, Category, MenuItem, Order, OrderItem, KitchenFile, WishlistItem, Coupon, DishReview
from .forms import (
    UserRegistrationForm,
    UserProfileUpdateForm,
    AdminUserProfileManageForm,
    MenuItemForm,
    CategoryForm,
    PaymentCheckoutForm,
    KitchenFileUploadForm,
    CouponForm,
    DishReviewForm,
)
from .decorators import role_required
from .utils import generate_order_invoice_pdf, generate_sales_csv_response, send_order_confirmation_email, sync_order_live_status


# ==============================================================================
# AUTHENTICATION & DISPATCH
# ==============================================================================

def register_view(request):
    """
    User Registration for Customer & Admin.
    Stores user credentials, phone, address, and role in SQLite3.
    """
    if request.user.is_authenticated:
        return redirect('dashboard_dispatch')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            
            role = form.cleaned_data.get('role', 'customer')
            # If registering as admin, also set is_staff
            if role == 'admin':
                user.is_staff = True
            user.save()

            phone = form.cleaned_data.get('phone', '')
            address = form.cleaned_data.get('address', '')

            UserProfile.objects.create(
                user=user,
                role=role,
                phone=phone,
                address=address
            )

            messages.success(request, f"Account successfully created as {role.upper()}! Please sign in.")
            return redirect('login')
        else:
            messages.error(request, "Enter all required information.")
    else:
        form = UserRegistrationForm()

    return render(request, 'auth/register.html', {'form': form})


def login_view(request):
    """
    User Login with Authentication and Session/Cookie initialization.
    """
    if request.user.is_authenticated:
        return redirect('dashboard_dispatch')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            # Session tracking
            request.session['user_role'] = getattr(user.profile, 'role', 'customer') if hasattr(user, 'profile') else 'admin'
            request.session.modified = True

            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            response = redirect('dashboard_dispatch')

            # Set a cookie to record last login timestamp (Cookie Requirement)
            now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            response.set_cookie('last_login_time', now_str, max_age=30*24*60*60)
            return response
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()

    return render(request, 'auth/login.html', {'form': form})


def logout_view(request):
    """
    User Logout: flushes session and redirects.
    """
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def dashboard_dispatch(request):
    """
    Role-based dispatch:
    - Admin -> Admin Dashboard
    - Customer -> Menu / Ordering Portal
    """
    profile = getattr(request.user, 'profile', None)
    if request.user.is_superuser or (profile and profile.role == 'admin'):
        return redirect('admin_dashboard')
    return redirect('menu')


# ==============================================================================
# CUSTOMER ROLES & VIEWS
# ==============================================================================

def home_view(request):
    """Public Landing Page with Cookie & Session Reading"""
    featured_items = MenuItem.objects.filter(is_available=True)[:6]
    categories = Category.objects.all()
    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(WishlistItem.objects.filter(user=request.user).values_list('menu_item_id', flat=True))

    # Read cookie if present
    last_visit = request.COOKIES.get('last_visit_time', 'First visit')

    response = render(request, 'home.html', {
        'featured_items': featured_items,
        'categories': categories,
        'last_visit': last_visit,
        'wishlist_ids': wishlist_ids,
    })

    # Set cookie for tracking visit time (Cookie Requirement)
    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    response.set_cookie('last_visit_time', now_str, max_age=14*24*60*60)
    return response


def menu_view(request):
    """
    Customer: Search items and filter by category and dietary preferences.
    Displays items with price, description, photo, and availability status.
    """
    categories = Category.objects.all()
    category_id = request.GET.get('category')
    query = request.GET.get('q', '').strip()
    veg_only = request.GET.get('veg')

    items = MenuItem.objects.all()

    # Category filter
    if category_id:
        items = items.filter(category_id=category_id)

    # Search filter
    if query:
        items = items.filter(Q(name__icontains=query) | Q(description__icontains=query))

    # Dietary filter
    if veg_only == '1':
        items = items.filter(is_veg=True)

    wishlist_ids = []
    if request.user.is_authenticated:
        wishlist_ids = list(WishlistItem.objects.filter(user=request.user).values_list('menu_item_id', flat=True))

    return render(request, 'customer/menu.html', {
        'items': items,
        'categories': categories,
        'selected_category': category_id,
        'query': query,
        'veg_only': veg_only == '1',
        'wishlist_ids': wishlist_ids,
    })


def _validate_and_compute_coupon(request, subtotal):
    """
    Helper to validate session-stored coupon_code and calculate discount.
    Returns (coupon_obj_or_None, discount_amount, error_message_or_None).
    """
    code = request.session.get('coupon_code')
    if not code or subtotal <= 0:
        return None, Decimal('0.00'), None

    try:
        coupon = Coupon.objects.get(code__iexact=code, is_active=True)
    except Coupon.DoesNotExist:
        request.session.pop('coupon_code', None)
        return None, Decimal('0.00'), "Coupon is invalid or expired."

    if coupon.is_first_order_only:
        if not request.user.is_authenticated:
            return None, Decimal('0.00'), "Please sign in to use first-order coupon."
        has_previous_orders = Order.objects.filter(customer=request.user).exclude(status='CANCELLED').exists()
        if has_previous_orders:
            request.session.pop('coupon_code', None)
            return None, Decimal('0.00'), f"Coupon '{coupon.code}' is valid for your first order only."

    if subtotal < coupon.min_order_amount:
        return None, Decimal('0.00'), f"Minimum order of ₹{coupon.min_order_amount} required for '{coupon.code}'."

    discount_amount = (subtotal * Decimal(coupon.discount_percent) / Decimal('100')).quantize(Decimal('0.01'))
    if discount_amount > subtotal:
        discount_amount = subtotal
    return coupon, discount_amount, None


def cart_view(request):
    """
    Customer Cart: Uses Django session to store items, adjust quantities, and apply coupons.
    """
    cart = request.session.get('cart', {})
    cart_items = []
    subtotal = Decimal('0.00')

    for item_id, item_data in cart.items():
        try:
            menu_item = MenuItem.objects.get(id=int(item_id))
            qty = int(item_data['quantity'])
            item_subtotal = menu_item.price * qty
            subtotal += item_subtotal
            cart_items.append({
                'menu_item': menu_item,
                'quantity': qty,
                'subtotal': item_subtotal,
                'is_available': menu_item.is_available
            })
        except MenuItem.DoesNotExist:
            continue

    coupon, discount_amount, coupon_error = _validate_and_compute_coupon(request, subtotal)
    if coupon_error:
        messages.warning(request, coupon_error)

    discounted_subtotal = max(Decimal('0.00'), subtotal - discount_amount)
    tax_amount = (discounted_subtotal * Decimal('0.05')).quantize(Decimal('0.01'))  # 5% GST
    delivery_fee = Decimal('30.00') if subtotal > 0 else Decimal('0.00')
    total_amount = discounted_subtotal + tax_amount + delivery_fee

    available_coupons = Coupon.objects.filter(is_active=True)

    return render(request, 'customer/cart.html', {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'applied_coupon': coupon,
        'discount_amount': discount_amount,
        'tax_amount': tax_amount,
        'delivery_fee': delivery_fee,
        'total_amount': total_amount,
        'available_coupons': available_coupons,
    })


def apply_coupon_view(request):
    """Apply a coupon code to the current session cart."""
    if request.method == 'POST':
        code = request.POST.get('coupon_code', '').strip().upper()
        if not code:
            messages.warning(request, "Please enter a coupon code.")
            return redirect(request.POST.get('next', 'cart'))

        try:
            coupon = Coupon.objects.get(code__iexact=code, is_active=True)
        except Coupon.DoesNotExist:
            messages.error(request, f"Coupon code '{code}' is invalid or inactive.")
            return redirect(request.POST.get('next', 'cart'))

        if coupon.is_first_order_only:
            if not request.user.is_authenticated:
                messages.warning(request, "Please sign in first to apply first-order coupons.")
                return redirect('login')
            if Order.objects.filter(customer=request.user).exclude(status='CANCELLED').exists():
                messages.error(request, f"Coupon '{coupon.code}' is only valid on your first order!")
                return redirect(request.POST.get('next', 'cart'))

        request.session['coupon_code'] = coupon.code
        request.session.modified = True
        messages.success(request, f"Coupon '{coupon.code}' ({coupon.discount_percent}% OFF) applied!")

    return redirect(request.POST.get('next', 'cart'))


def remove_coupon_view(request):
    """Remove applied coupon from session."""
    request.session.pop('coupon_code', None)
    request.session.modified = True
    messages.info(request, "Coupon removed.")
    return redirect(request.GET.get('next', 'cart'))


def add_to_cart_view(request, item_id):
    """
    Customer: Add item to session cart.
    Prevents adding if item is marked as over / out of stock.
    """
    item = get_object_or_404(MenuItem, id=item_id)
    if not item.is_available:
        messages.error(request, f"Sorry, '{item.name}' is currently over / out of stock!")
        return redirect('menu')

    cart = request.session.get('cart', {})
    str_id = str(item_id)

    if str_id in cart:
        cart[str_id]['quantity'] += 1
    else:
        cart[str_id] = {
            'name': item.name,
            'price': str(item.price),
            'quantity': 1
        }

    request.session['cart'] = cart
    request.session.modified = True
    messages.success(request, f"Added '{item.name}' to your cart.")

    next_url = request.GET.get('next', 'menu')
    if next_url == 'cart':
        return redirect('cart')
    return redirect('menu')


def update_cart_quantity_view(request, item_id, action):
    """
    Customer: Adjust quantity (increment, decrement, remove) stored in session.
    """
    cart = request.session.get('cart', {})
    str_id = str(item_id)

    if str_id in cart:
        if action == 'increase':
            cart[str_id]['quantity'] += 1
        elif action == 'decrease':
            cart[str_id]['quantity'] -= 1
            if cart[str_id]['quantity'] <= 0:
                del cart[str_id]
        elif action == 'remove':
            del cart[str_id]

        request.session['cart'] = cart
        request.session.modified = True

    return redirect('cart')


@login_required
def payment_checkout_view(request):
    """
    Customer: Place Order & Payment Page.
    - Displays delivery address (with ability to edit).
    - Total cost with itemized breakdown: Subtotal, Tax (5%), Delivery charges.
    - Choose payment method (COD, UPI/QR, Card, Net Banking).
    - Saves order to SQLite3 database.
    """
    cart = request.session.get('cart', {})
    if not cart:
        messages.warning(request, "Your cart is empty! Please add dishes to order.")
        return redirect('menu')

    # Calculate item details & cost breakdown
    order_items_data = []
    subtotal = Decimal('0.00')
    has_unavailable = False

    for item_id, item_data in cart.items():
        try:
            menu_item = MenuItem.objects.get(id=int(item_id))
            if not menu_item.is_available:
                has_unavailable = True
                messages.error(request, f"'{menu_item.name}' is out of stock! Please remove it from your cart.")
            qty = int(item_data['quantity'])
            item_subtotal = menu_item.price * qty
            subtotal += item_subtotal
            order_items_data.append((menu_item, qty, item_subtotal))
        except MenuItem.DoesNotExist:
            continue

    if has_unavailable:
        return redirect('cart')

    coupon, discount_amount, coupon_error = _validate_and_compute_coupon(request, subtotal)
    if coupon_error:
        messages.warning(request, coupon_error)

    discounted_subtotal = max(Decimal('0.00'), subtotal - discount_amount)
    tax_amount = (discounted_subtotal * Decimal('0.05')).quantize(Decimal('0.01'))
    delivery_fee = Decimal('30.00')
    total_amount = discounted_subtotal + tax_amount + delivery_fee
    available_coupons = Coupon.objects.filter(is_active=True)

    if request.method == 'POST':
        if not request.user.email:
            messages.error(request, "Enter all required information. Please add your email in Manage Profile before placing an order.")
            return redirect('profile')
        form = PaymentCheckoutForm(request.POST)
        if form.is_valid():
            # Create Order in SQLite3
            order = Order.objects.create(
                customer=request.user,
                customer_name=form.cleaned_data['customer_name'],
                customer_phone=form.cleaned_data['customer_phone'],
                delivery_address=form.cleaned_data['delivery_address'],
                special_instructions=form.cleaned_data['special_instructions'],
                subtotal=subtotal,
                coupon_code=coupon.code if coupon else None,
                discount_amount=discount_amount,
                tax_amount=tax_amount,
                delivery_fee=delivery_fee,
                total_amount=total_amount,
                payment_method=form.cleaned_data['payment_method'],
                payment_status='PAID' if form.cleaned_data['payment_method'] != 'COD' else 'PENDING',
                status='PENDING'
            )

            # Create Order Items in SQLite3
            for menu_item, qty, item_subtotal in order_items_data:
                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    item_name=menu_item.name,
                    price=menu_item.price,
                    quantity=qty,
                    subtotal=item_subtotal
                )

            # Clear session cart & coupon and save last order in session
            request.session['cart'] = {}
            request.session.pop('coupon_code', None)
            request.session['last_order_id'] = order.id
            request.session.modified = True

            # Send order confirmation email with Tax Invoice PDF attached
            email_sent, email_info = send_order_confirmation_email(order)
            if email_sent and email_info == 'smtp':
                messages.success(request, f"Order #{order.order_number} confirmed! Tax invoice emailed to {request.user.email}.")
            elif email_sent and email_info == 'file':
                messages.success(request, f"Order #{order.order_number} confirmed! Invoice saved to sent_emails/ (configure .env for Gmail SMTP).")
            else:
                messages.warning(request, f"Order #{order.order_number} confirmed! Email could not be sent: {email_info}")
            return redirect('order_detail', order_id=order.id)
        else:
            messages.error(request, "Enter all required information.")
    else:
        # Pre-fill user profile info from SQLite3
        profile = getattr(request.user, 'profile', None)
        initial_data = {
            'customer_name': f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username,
            'customer_phone': profile.phone if profile else '',
            'delivery_address': profile.address if profile else '',
            'payment_method': 'COD'
        }
        form = PaymentCheckoutForm(initial=initial_data)

    return render(request, 'customer/payment_checkout.html', {
        'form': form,
        'order_items': order_items_data,
        'subtotal': subtotal,
        'applied_coupon': coupon,
        'discount_amount': discount_amount,
        'tax_amount': tax_amount,
        'delivery_fee': delivery_fee,
        'total_amount': total_amount,
        'available_coupons': available_coupons,
    })


@login_required
def order_history_view(request):
    """
    Customer: See past orders with order status, total, and receipt download.
    """
    orders = Order.objects.filter(customer=request.user).order_by('-created_at')
    for order in orders:
        sync_order_live_status(order)
    return render(request, 'customer/order_history.html', {'orders': orders})


@login_required
def order_detail_view(request, order_id):
    """
    Customer: View detailed order tracking, cost breakdown, and invoice button.
    """
    order = get_object_or_404(Order, id=order_id)
    profile = getattr(request.user, 'profile', None)

    # Permission check: customer can only see their own order; admin can view all
    if not request.user.is_superuser and (not profile or profile.role != 'admin') and order.customer != request.user:
        messages.error(request, "Access denied.")
        return redirect('order_history')

    sync_order_live_status(order)
    return render(request, 'customer/order_detail.html', {'order': order})


@login_required
def order_status_json_view(request, order_id):
    """
    JSON endpoint for Live Order Tracking polling on order_detail.html.
    Automatically advances status based on elapsed time and returns current state.
    """
    order = get_object_or_404(Order, id=order_id)
    profile = getattr(request.user, 'profile', None)

    if not request.user.is_superuser and (not profile or profile.role != 'admin') and order.customer != request.user:
        return JsonResponse({'error': 'Access denied'}, status=403)

    sync_order_live_status(order)
    elapsed_sec = int((timezone.now() - order.created_at).total_seconds())
    return JsonResponse({
        'status': order.status,
        'status_display': order.get_status_display(),
        'payment_status': order.payment_status,
        'elapsed_seconds': elapsed_sec,
    })


@login_required
def cancel_order_view(request, order_id):
    """
    Customer: Cancel an order if it is still PENDING or PREPARING.
    """
    order = get_object_or_404(Order, id=order_id, customer=request.user)
    if request.method == 'POST':
        if order.status in ('PENDING', 'PREPARING'):
            order.status = 'CANCELLED'
            order.save(update_fields=['status', 'updated_at'])
            messages.info(request, f"Order #{order.order_number} has been cancelled. Refund will be initiated by Admin shortly.")
        else:
            messages.error(request, "This order can no longer be cancelled.")
    return redirect('order_detail', order_id=order.id)


@login_required
def download_invoice_view(request, order_id):
    """
    Customer: Download Invoice as PDF (File Download Requirement).
    """
    order = get_object_or_404(Order, id=order_id)
    profile = getattr(request.user, 'profile', None)

    if not request.user.is_superuser and (not profile or profile.role != 'admin') and order.customer != request.user:
        messages.error(request, "Access denied.")
        return redirect('order_history')

    pdf_bytes = generate_order_invoice_pdf(order)
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Invoice_{order.order_number}.pdf"'
    return response


@login_required
def profile_view(request):
    """
    Customer / Admin: Manage Profile.
    View and edit user information (name, email, phone, address) saved in SQLite3.
    """
    profile = getattr(request.user, 'profile', None)

    if request.method == 'POST':
        form = UserProfileUpdateForm(request.POST, request.FILES)
        if form.is_valid():
            # Update auth_user
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.email = form.cleaned_data['email']
            request.user.save()

            # Update UserProfile
            if profile:
                profile.phone = form.cleaned_data['phone']
                profile.address = form.cleaned_data['address']
                if 'avatar' in request.FILES:
                    profile.avatar = request.FILES['avatar']
                elif request.POST.get('clear_avatar') == '1':
                    if profile.avatar:
                        profile.avatar.delete(save=False)
                    profile.avatar = None
                profile.save()

            messages.success(request, "Profile updated successfully!")
            return redirect('profile')
    else:
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
            'phone': profile.phone if profile else '',
            'address': profile.address if profile else '',
        }
        form = UserProfileUpdateForm(initial=initial_data)

    return render(request, 'customer/profile.html', {
        'form': form,
        'profile': profile
    })


@login_required
def wishlist_view(request):
    """
    Customer: View saved favorite dishes in Wishlist.
    """
    wishlist_items = WishlistItem.objects.filter(user=request.user).select_related('menu_item', 'menu_item__category').order_by('-created_at')
    return render(request, 'customer/wishlist.html', {'wishlist_items': wishlist_items})


@login_required
def toggle_wishlist_view(request, item_id):
    """
    Customer: Add or remove a dish from Wishlist / Favorites.
    """
    menu_item = get_object_or_404(MenuItem, id=item_id)
    wishlist_entry, created = WishlistItem.objects.get_or_create(user=request.user, menu_item=menu_item)
    if created:
        messages.success(request, f"Added '{menu_item.name}' to your Favorites!")
    else:
        wishlist_entry.delete()
        messages.info(request, f"Removed '{menu_item.name}' from your Favorites.")

    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or 'menu'
    return redirect(next_url)


def dish_detail_view(request, item_id):
    """
    Dish Detail & Reviews Page:
    Displays dish info, average rating, all customer reviews, and allows eligible customers (who ordered it) to rate/review.
    """
    item = get_object_or_404(MenuItem, id=item_id)
    reviews = item.reviews.select_related('user', 'user__profile').all()
    is_wishlisted = False
    can_review = False
    existing_review = None

    if request.user.is_authenticated:
        is_wishlisted = WishlistItem.objects.filter(user=request.user, menu_item=item).exists()
        # Check if user has ordered this dish (not cancelled)
        has_ordered = OrderItem.objects.filter(
            order__customer=request.user,
            menu_item=item
        ).exclude(order__status='CANCELLED').exists()
        can_review = has_ordered
        existing_review = DishReview.objects.filter(user=request.user, menu_item=item).first()

    form = DishReviewForm(instance=existing_review) if can_review else None

    return render(request, 'customer/dish_detail.html', {
        'item': item,
        'reviews': reviews,
        'is_wishlisted': is_wishlisted,
        'can_review': can_review,
        'existing_review': existing_review,
        'form': form,
    })


@login_required
def submit_review_view(request, item_id):
    """
    Customer: Submit or update rating & review for an ordered dish.
    """
    item = get_object_or_404(MenuItem, id=item_id)
    has_ordered = OrderItem.objects.filter(
        order__customer=request.user,
        menu_item=item
    ).exclude(order__status='CANCELLED').exists()

    if not has_ordered:
        messages.error(request, "You can only review dishes you have ordered!")
        return redirect('dish_detail', item_id=item.id)

    if request.method == 'POST':
        existing = DishReview.objects.filter(user=request.user, menu_item=item).first()
        form = DishReviewForm(request.POST, instance=existing)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.menu_item = item
            review.save()
            messages.success(request, f"Thank you! Your {review.rating}★ review for '{item.name}' has been saved.")

    next_url = request.POST.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('dish_detail', item_id=item.id)


# ==============================================================================
# ADMIN ROLES & VIEWS
# ==============================================================================

@role_required('admin')
def admin_dashboard_view(request):
    """
    Admin: View Dashboard with metrics, revenue, orders, and food items.
    """
    for active_order in Order.objects.exclude(status__in=['DELIVERED', 'CANCELLED']):
        sync_order_live_status(active_order)

    raw_revenue = Order.objects.filter(status='DELIVERED').aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal('0.00')
    total_revenue = Decimal(str(raw_revenue)).quantize(Decimal('0.01'))
    total_orders = Order.objects.count()
    active_items_count = MenuItem.objects.filter(is_available=True).count()
    total_items_count = MenuItem.objects.count()
    total_users_count = User.objects.filter(profile__role='customer').count()
    recent_orders = Order.objects.select_related('customer').order_by('-created_at')[:8]
    files_count = KitchenFile.objects.count()

    return render(request, 'admin_panel/dashboard.html', {
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'active_items_count': active_items_count,
        'total_items_count': total_items_count,
        'total_users_count': total_users_count,
        'recent_orders': recent_orders,
        'files_count': files_count
    })


@role_required('admin')
def admin_update_order_status_view(request, order_id):
    """
    Admin: Update order status (Pending -> Preparing -> Ready -> Delivered / Cancelled).
    Updates Delivered Revenue on the Admin Dashboard when marked Delivered.
    """
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            if new_status == 'DELIVERED':
                order.payment_status = 'PAID'
            order.save()
            messages.success(request, f"Order #{order.order_number} status updated to '{order.get_status_display()}'.")

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'admin_dashboard'
    return redirect(next_url)


@role_required('admin')
def admin_initiate_refund_view(request, order_id):
    """
    Admin: Initiate a refund (4 to 5 days) for a cancelled order.
    - COD orders -> refunded to App Wallet
    - UPI / Card / NetBanking -> refunded to original payment method
    """
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        if order.status != 'CANCELLED':
            messages.error(request, f"Order #{order.order_number} must be Cancelled before initiating a refund.")
        elif order.refund_status != 'NONE':
            messages.info(request, f"Refund has already been initiated for Order #{order.order_number}.")
        else:
            if order.payment_method == 'COD':
                destination = "Cloud Platter App Wallet"
            else:
                destination = f"Original Payment Method ({order.get_payment_method_display()})"
            order.refund_status = 'INITIATED'
            order.refund_destination = destination
            order.refund_initiated_at = timezone.now()
            order.save(update_fields=['refund_status', 'refund_destination', 'refund_initiated_at', 'updated_at'])
            messages.success(
                request,
                f"Refund initiated for Order #{order.order_number} (₹{order.total_amount:.2f}) to {destination} — expected within 4 to 5 business days."
            )

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'admin_dashboard'
    return redirect(next_url)


@role_required('admin')
def menu_item_list_view(request):
    """
    Admin: Manage Food Items (CRUD - Read).
    Shows items with cost, photos, and availability status.
    """
    items = MenuItem.objects.select_related('category').order_by('category__name', 'name')
    return render(request, 'admin_panel/menu_crud.html', {'items': items})


@role_required('admin')
def menu_item_create_view(request):
    """
    Admin: Add items with cost and upload images (CRUD - Create).
    """
    if request.method == 'POST':
        form = MenuItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save()
            messages.success(request, f"Food item '{item.name}' added to menu with price ₹{item.price}.")
            return redirect('menu_item_list')
    else:
        form = MenuItemForm()

    return render(request, 'admin_panel/item_form.html', {
        'form': form,
        'title': 'Add New Food Item'
    })


@role_required('admin')
def menu_item_update_view(request, id):
    """
    Admin: Edit items with cost and image upload (CRUD - Update).
    """
    item = get_object_or_404(MenuItem, id=id)
    if request.method == 'POST':
        form = MenuItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f"Food item '{item.name}' updated successfully.")
            return redirect('menu_item_list')
    else:
        form = MenuItemForm(instance=item)

    return render(request, 'admin_panel/item_form.html', {
        'form': form,
        'item': item,
        'title': f"Edit Food Item: {item.name}"
    })


@role_required('admin')
def menu_item_delete_view(request, id):
    """
    Admin: Delete food item (CRUD - Delete).
    """
    item = get_object_or_404(MenuItem, id=id)
    if request.method == 'POST':
        item_name = item.name
        item.delete()
        messages.success(request, f"Food item '{item_name}' removed from menu.")
        return redirect('menu_item_list')

    return render(request, 'admin_panel/item_confirm_delete.html', {'item': item})


@role_required('admin')
def toggle_item_availability_view(request, id):
    """
    Admin: Notify whether an item is available or over (Out of Stock).
    One-click status switch for fast kitchen management.
    """
    item = get_object_or_404(MenuItem, id=id)
    item.is_available = not item.is_available
    item.save()

    status_str = "Available / In Stock" if item.is_available else "Over / Out of Stock"
    messages.info(request, f"'{item.name}' status changed to: {status_str}.")
    return redirect('menu_item_list')


@role_required('admin')
def file_manager_view(request):
    """
    Admin: Manage Files (CRUD).
    Upload files, view, download, and delete them.
    """
    files = KitchenFile.objects.select_related('uploaded_by').order_by('-uploaded_at')

    if request.method == 'POST':
        form = KitchenFileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            kfile = form.save(commit=False)
            kfile.uploaded_by = request.user
            kfile.save()
            messages.success(request, f"File '{kfile.title}' uploaded successfully.")
            return redirect('file_manager')
    else:
        form = KitchenFileUploadForm()

    return render(request, 'admin_panel/file_manager.html', {
        'files': files,
        'form': form
    })


@role_required('admin')
def file_delete_view(request, id):
    """
    Admin: Delete an uploaded file (Manage Files CRUD).
    """
    kfile = get_object_or_404(KitchenFile, id=id)
    title = kfile.title
    kfile.file.delete(save=False) # remove physical file
    kfile.delete()
    messages.success(request, f"File '{title}' deleted.")
    return redirect('file_manager')


@role_required('admin')
def user_list_view(request):
    """
    Admin: See User Details with their Order History (DBMS & Admin Requirement).
    Displays all stored users in SQLite3 with total orders and spending.
    """
    profiles = UserProfile.objects.select_related('user').annotate(
        order_count=Count('user__orders'),
        total_spent=Sum('user__orders__total_amount')
    ).order_by('-created_at')

    return render(request, 'admin_panel/user_orders.html', {'profiles': profiles})


@role_required('admin')
def user_order_history_view(request, user_id):
    """
    Admin: View complete order history of a specific user.
    """
    target_user = get_object_or_404(User, id=user_id)
    orders = Order.objects.filter(customer=target_user).order_by('-created_at')
    return render(request, 'admin_panel/user_order_detail.html', {
        'target_user': target_user,
        'orders': orders
    })


@role_required('admin')
def admin_edit_user_profile_view(request, user_id):
    """
    Admin: Manage & edit any user's profile, role, contact details, and profile picture.
    """
    target_user = get_object_or_404(User, id=user_id)
    profile, _ = UserProfile.objects.get_or_create(user=target_user)

    if request.method == 'POST':
        form = AdminUserProfileManageForm(request.POST, request.FILES)
        if form.is_valid():
            target_user.first_name = form.cleaned_data['first_name']
            target_user.last_name = form.cleaned_data['last_name']
            target_user.email = form.cleaned_data['email']
            new_role = form.cleaned_data['role']
            target_user.is_staff = (new_role == 'admin') or target_user.is_superuser
            target_user.save()

            profile.role = new_role
            profile.phone = form.cleaned_data['phone']
            profile.address = form.cleaned_data['address']
            if 'avatar' in request.FILES:
                profile.avatar = request.FILES['avatar']
            elif request.POST.get('clear_avatar') == '1':
                if profile.avatar:
                    profile.avatar.delete(save=False)
                profile.avatar = None
            profile.save()

            messages.success(request, f"Profile for '{target_user.username}' updated successfully.")
            return redirect('user_list')
    else:
        form = AdminUserProfileManageForm(initial={
            'first_name': target_user.first_name,
            'last_name': target_user.last_name,
            'email': target_user.email,
            'role': profile.role,
            'phone': profile.phone or '',
            'address': profile.address or '',
        })

    return render(request, 'admin_panel/user_profile_edit.html', {
        'target_user': target_user,
        'profile': profile,
        'form': form,
    })


@role_required('admin')
def admin_coupon_list_view(request):
    """Admin: Manage Coupons & Discounts"""
    coupons = Coupon.objects.order_by('-created_at')
    form = CouponForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        c = form.save(commit=False)
        c.code = c.code.upper().strip()
        c.save()
        messages.success(request, f"Coupon '{c.code}' ({c.discount_percent}% OFF) created.")
        return redirect('admin_coupon_list')
    return render(request, 'admin_panel/coupons.html', {'coupons': coupons, 'form': form})


@role_required('admin')
def admin_toggle_coupon_view(request, id):
    coupon = get_object_or_404(Coupon, id=id)
    coupon.is_active = not coupon.is_active
    coupon.save()
    messages.info(request, f"Coupon '{coupon.code}' is now {'Active' if coupon.is_active else 'Inactive'}.")
    return redirect('admin_coupon_list')


@role_required('admin')
def category_list_view(request):
    """Admin: Manage Food Categories (List & Create)"""
    categories = Category.objects.annotate(dish_count=Count('items')).order_by('name')
    form = CategoryForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        cat = form.save()
        messages.success(request, f"Category '{cat.name}' created.")
        return redirect('category_list')

    return render(request, 'admin_panel/categories.html', {
        'categories': categories,
        'form': form,
        'editing_category': None,
    })


@role_required('admin')
def category_update_view(request, id):
    """Admin: Edit an existing Food Category"""
    category = get_object_or_404(Category, id=id)
    categories = Category.objects.annotate(dish_count=Count('items')).order_by('name')
    form = CategoryForm(request.POST or None, instance=category)

    if request.method == 'POST' and form.is_valid():
        cat = form.save()
        messages.success(request, f"Category '{cat.name}' updated successfully.")
        return redirect('category_list')

    return render(request, 'admin_panel/categories.html', {
        'categories': categories,
        'form': form,
        'editing_category': category,
    })


@role_required('admin')
def category_delete_view(request, id):
    """Admin: Delete a Food Category"""
    category = get_object_or_404(Category, id=id)
    if request.method == 'POST':
        cat_name = category.name
        category.delete()
        messages.success(request, f"Category '{cat_name}' deleted.")
    return redirect('category_list')


@role_required('admin')
def export_sales_csv_view(request):
    """
    Admin: Download daily sales CSV.
    """
    orders = Order.objects.order_by('-created_at')
    return generate_sales_csv_response(orders)
