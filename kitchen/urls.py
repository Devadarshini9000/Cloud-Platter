from django.urls import path
from . import views

urlpatterns = [
    # Public & Landing
    path('', views.home_view, name='home'),
    path('dashboard/', views.dashboard_dispatch, name='dashboard_dispatch'),

    # Authentication
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Customer Features
    path('menu/', views.menu_view, name='menu'),
    path('menu/dish/<int:item_id>/', views.dish_detail_view, name='dish_detail'),
    path('menu/dish/<int:item_id>/review/', views.submit_review_view, name='submit_review'),
    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('wishlist/toggle/<int:item_id>/', views.toggle_wishlist_view, name='toggle_wishlist'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:item_id>/', views.add_to_cart_view, name='add_to_cart'),
    path('cart/update/<int:item_id>/<str:action>/', views.update_cart_quantity_view, name='update_cart_quantity'),
    path('cart/apply-coupon/', views.apply_coupon_view, name='apply_coupon'),
    path('cart/remove-coupon/', views.remove_coupon_view, name='remove_coupon'),
    path('checkout/', views.payment_checkout_view, name='checkout'),
    path('orders/', views.order_history_view, name='order_history'),
    path('orders/<int:order_id>/', views.order_detail_view, name='order_detail'),
    path('orders/<int:order_id>/status-json/', views.order_status_json_view, name='order_status_json'),
    path('orders/<int:order_id>/cancel/', views.cancel_order_view, name='cancel_order'),
    path('orders/<int:order_id>/invoice/', views.download_invoice_view, name='download_invoice'),
    path('profile/', views.profile_view, name='profile'),

    # Admin Features
    path('admin-panel/dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-panel/orders/<int:order_id>/status/', views.admin_update_order_status_view, name='admin_update_order_status'),
    path('admin-panel/orders/<int:order_id>/initiate-refund/', views.admin_initiate_refund_view, name='admin_initiate_refund'),
    path('admin-panel/menu/', views.menu_item_list_view, name='menu_item_list'),
    path('admin-panel/menu/create/', views.menu_item_create_view, name='menu_item_create'),
    path('admin-panel/menu/update/<int:id>/', views.menu_item_update_view, name='menu_item_update'),
    path('admin-panel/menu/delete/<int:id>/', views.menu_item_delete_view, name='menu_item_delete'),
    path('admin-panel/menu/toggle-availability/<int:id>/', views.toggle_item_availability_view, name='toggle_item_availability'),
    
    # Admin Manage Files (Upload, View, Download, Delete)
    path('admin-panel/files/', views.file_manager_view, name='file_manager'),
    path('admin-panel/files/delete/<int:id>/', views.file_delete_view, name='file_delete'),

    # Admin User Details, Profile Management & Order History Inspector
    path('admin-panel/users/', views.user_list_view, name='user_list'),
    path('admin-panel/users/<int:user_id>/orders/', views.user_order_history_view, name='user_order_history'),
    path('admin-panel/users/<int:user_id>/edit/', views.admin_edit_user_profile_view, name='admin_edit_user_profile'),

    # Admin Coupons & Utilities
    path('admin-panel/coupons/', views.admin_coupon_list_view, name='admin_coupon_list'),
    path('admin-panel/coupons/toggle/<int:id>/', views.admin_toggle_coupon_view, name='admin_toggle_coupon'),
    path('admin-panel/categories/', views.category_list_view, name='category_list'),
    path('admin-panel/categories/update/<int:id>/', views.category_update_view, name='category_update'),
    path('admin-panel/categories/delete/<int:id>/', views.category_delete_view, name='category_delete'),
    path('admin-panel/export-sales-csv/', views.export_sales_csv_view, name='export_sales_csv'),
]
