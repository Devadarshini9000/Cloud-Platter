# Cloud Platter: A Role-Based Cloud Kitchen & Order Fulfillment System
**Comprehensive Technical Documentation (Frontend Features & Backend Database Workflow)**

| Attribute | Details |
| :--- | :--- |
| **Project Title** | Cloud Platter: A Role-Based Cloud Kitchen & Order Fulfillment System |
| **Academic Domain** | Web Technology (WebTech) & Database Management Systems (DBMS) |
| **Backend & Database** | Python 3.13, Django 6.1 (MVT), SQLite3 (`db.sqlite3`) |
| **Frontend Stack** | HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3.3, Bootstrap Icons |
| **Document & Media Engines** | ReportLab 4.4.9 (Tax Invoice PDF), Pillow 11.1.0 (Images), Gmail SMTP |
| **User Roles** | 2 Roles — **Customer** and **Admin / Kitchen Manager** |
| **Currency & Region** | India — Indian Rupee (`₹` / INR), GST (CGST 2.5% + SGST 2.5%), HSN 996331 |

---

## 1. Executive Summary & Problem Statement

### 1.1 Real-World Cause
Cloud kitchens (delivery-only virtual kitchens) operate without physical dine-in spaces, relying entirely on digital workflows for ordering, stock visibility, billing, hygiene documentation, and fulfillment. Manual handling causes order errors, paper invoice waste, unmonitored stock-outs, and delayed customer communication.

### 1.2 Solution Overview
**Cloud Platter** unifies a responsive customer ordering storefront with an administrative operations hub backed by a normalized SQLite3 relational database. It implements Role-Based Access Control (RBAC), full CRUD pipelines, session-based carts & coupons, client-side cookies, file upload/download, automated Indian Tax Invoice PDFs, live time-based order tracking, Gmail SMTP notifications, and admin-initiated cancellation refunds.

---

## 2. System Architecture & Methodology (Django MVT)

Cloud Platter follows Django's **Model–View–Template (MVT)** architecture:

```mermaid
flowchart TD
    Browser["Client Browser (HTML5 + CSS3 + Bootstrap 5 + JS)"] -->|"HTTP GET / POST / AJAX"| Urls["URL Dispatcher (kitchen/urls.py)"]
    Urls -->|"Routes Request"| Views["View Controllers (kitchen/views.py)"]
    Views <-->|"RBAC Check"| Decorators["@role_required & Form Validators"]
    Views <-->|"ORM Queries"| Models["Relational Models (kitchen/models.py)"]
    Views <-->|"State Management"| SessCookie["Sessions (Cart, Coupon) & Cookies"]
    Views -->|"PDF & Email"| Utils["ReportLab Tax Invoice & Gmail SMTP"]
    Models <-->|"ACID SQL Transactions"| SQLite[("SQLite3 Database (db.sqlite3)")]
    Views -->|"Renders Context"| Templates["Django Templates (templates/)"]
    Templates -->|"HTML / JSON Response"| Browser
```

### Request-Response & Security Methodology
1. **Authentication & Authorization:** PBKDF2-SHA256 salted password hashing (`auth_user`), CSRF tokens (`{% csrf_token %}`) on all state-changing forms, and `@role_required('admin')` decorator restricting management routes.
2. **Strict Input Validation:** Registration and checkout forms enforce complete user credentials, 10-digit phone numbers, complete delivery addresses, and strong passwords (8+ characters with uppercase, lowercase, and special characters).
3. **Media & Static Routing:** Uploaded dish images (`media/menu_items/`), user avatars (`media/profile_pics/`), and operational documents (`media/kitchen_files/`) are served via `MEDIA_URL` and indexed in SQLite3.

---

## 3. Frontend Architecture & All Features

### 3.1 UI/UX Design & Responsive Styling (`static/css/style.css` & `templates/base.html`)
* **Theme & Layout:** CSS3 custom properties (`--primary-color: #e63946`, `--secondary-color: #1d3557`), sticky dark navigation bar, responsive Bootstrap 5 grid, hover-elevated cards, and Veg/Non-Veg dietary badges.
* **Image Sizing Fix:** Dish cards use `.dish-img-container` (`height: 240px`, flex-centered) with `object-fit: contain` so both wide food platters and tall beverage glasses (*Berry Mint Sparkler*, *Belgian Dark Chocolate Shake*) display completely without vertical cropping.
* **Styled Confirmation & Alert Modals (`#cpConfirmModal`):** All browser-native `confirm()` and `alert()` pop-ups are replaced by a unified Bootstrap 5 modal in `base.html` and `static/js/main.js` (used for Order Cancellation, Refund Initiation, Category Deletion, File Deletion, and 10MB File Size Alerts).
* **Session & Cookie Status Bar:** A live banner below the navbar reads `request.COOKIES.last_login_time` / `last_visit_time` and displays the session cart count badge (`request.session.cart|length`).

### 3.2 Customer Portal Features
1. **Registration & Sign In (`/register/`, `/login/`):**
   * Role selection (`Customer` / `Admin`), strong password enforcement, required email (Gmail), 10-digit phone, and address.
   * Sets `last_login_time` cookie (30 days) and `request.session['user_role']` on login.
2. **Menu Discovery (`/menu/`, `/menu/dish/<id>/`):**
   * Instant client-side JavaScript search (`#menuSearchInput`) filtering dish cards by name, description, or category without page reload.
   * Server-side category pill filters, **Veg Only** toggle, and live stock status badges (**Available** vs. **Over / Out of Stock**).
   * Average star rating badge (`★ 5.0 (1)`) linking to the Dish Detail & Reviews page.
3. **Wishlist & Favorites (`/wishlist/`, `/wishlist/toggle/<id>/`):**
   * Heart icon toggle on every dish card in `home.html`, `menu.html`, and `dish_detail.html` to save/remove favorite dishes in `kitchen_wishlistitem`.
4. **Session Shopping Cart & Coupons (`/cart/`, `/cart/apply-coupon/`):**
   * Items and quantities (`+`, `-`, `Remove`) stored in `request.session['cart']`.
   * Coupon input box supporting `FIRST30` (30% off first order only), `FESTIVE20` (20% off orders $\ge$ ₹20.00), and `CLOUD10` (10% off all orders), persisted in `request.session['coupon_code']`.
5. **Payment & Checkout Page (`/checkout/`):**
   * Pre-fills customer name, phone, and delivery address from `UserProfile` with **inline editing** for the current order.
   * Live cost breakdown in INR (`₹`): **Items Subtotal**, **Coupon Discount**, **Tax & GST (5%)**, **Delivery Fee (₹30.00)**, and **Grand Total**.
   * Payment method selector: **Cash on Delivery (COD)**, **UPI / QR Code Scan**, **Credit / Debit Card**, and **Net Banking**.
6. **Live Order Tracking & Cancellation (`/orders/<id>/`, `/orders/<id>/status-json/`):**
   * Visual 4-stage progress tracker updating automatically every **5 seconds** via `fetch()` AJAX polling:
     * `0 – 1 min` $\rightarrow$ **Order Placed (`PENDING`)**
     * `1 – 2 mins` $\rightarrow$ **In Kitchen / Preparing (`PREPARING`)**
     * `2 – 4 mins` $\rightarrow$ **Ready for Dispatch (`READY`)**
     * `4 – 6 mins` $\rightarrow$ **Delivered (`DELIVERED`)**
   * Customers can cancel orders in `PENDING` or `PREPARING` state via a styled confirmation modal and see real-time **Refund Initiated (4 to 5 business days)** banners showing the destination (`Cloud Platter App Wallet` for COD, or original UPI/Card/Net Banking method).
7. **PDF Tax Invoice & Email Notification (`/orders/<id>/invoice/`):**
   * One-click download of an official Indian Tax Invoice PDF (HSN `996331`, CGST `2.5%` + SGST `2.5%`, amount in words, FSSAI details) + automatic Gmail SMTP delivery upon checkout.
8. **Verified Ratings & Reviews (`/menu/dish/<id>/review/`):**
   * Customers who have ordered a dish can submit or update a 1–5 star rating and text review, displayed with their profile avatar and a `Verified Buyer` badge.
9. **Manage Profile & Avatar (`/profile/`):**
   * Edit first name, last name, email, phone, default delivery address, and upload/remove profile picture (`avatar`).

### 3.3 Admin / Kitchen Manager Features
1. **Executive Dashboard (`/admin-panel/dashboard/`):**
   * KPI cards for **Delivered Revenue** (rounded to 2 decimal places, e.g. `₹5600.45`, auto-synced with live order deliveries), **Total Orders**, **Menu Items (In Stock / Total)**, and **Registered Users**.
   * Recent Customer Orders table with live status dropdown (`Pending` $\rightarrow$ `Delivered`) and **Initiate Refund** button for cancelled orders.
2. **Manage Food Items CRUD (`/admin-panel/menu/`):**
   * Full Create, Read, Update, Delete for dishes with cost (`₹`), prep time, dietary flag, and dish photo upload.
   * One-click **Mark as Over / Mark Available** toggle immediately disabling/enabling customer ordering.
3. **Manage Categories CRUD (`/admin-panel/categories/`):**
   * Create, inline Edit, and confirmation-guarded Delete buttons next to each food category.
4. **Manage Files CRUD (`/admin-panel/files/`):**
   * Upload, view/download, and delete operational documents (Food Safety Audits, Supplier Bills, Menu Brochures, Reports).
5. **User Details, Profile Management & Order History (`/admin-panel/users/`):**
   * Relational inspector showing all SQLite3 users with avatars, contact info, total orders, and total spent (`₹` rounded to 2 decimals).
   * **Manage Profile** (`/admin-panel/users/<id>/edit/`) lets Admin edit any user's role, details, and profile picture.
6. **Coupons Management & CSV Export (`/admin-panel/coupons/`, `/admin-panel/export-sales-csv/`):**
   * Create and enable/disable promo coupons; export all order financials to a downloadable CSV spreadsheet.

---

## 4. Backend & Complete Database Workflow (DBMS)

### 4.1 Database Connection (`kitchensync/settings.py`)
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
```

### 4.2 Entity-Relationship (ER) Schema Overview
The SQLite3 database comprises **10 core relational tables** (Django `auth_user` + `django_session` + 8 `kitchen_*` tables):

| Table Name | Primary Key | Foreign Keys & Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `auth_user` | `id` | `username` (`UNIQUE`) | Core credentials & PBKDF2-SHA256 hashed passwords |
| `kitchen_userprofile` | `id` | `user_id` (`1:1 FK` $\rightarrow$ `auth_user`, `UNIQUE`), `role` (`CHECK IN ('customer','admin')`) | Stores role, phone, default address, and `avatar` path |
| `kitchen_category` | `id` | `name` (`UNIQUE`) | Organizes menu dishes into culinary categories |
| `kitchen_menuitem` | `id` | `category_id` (`FK` $\rightarrow$ `kitchen_category`), `price >= 0` | Stores dish name, cost (`₹`), veg flag, prep time, `image`, `is_available` |
| `kitchen_order` | `id` | `customer_id` (`FK` $\rightarrow$ `auth_user`), `order_number` (`UNIQUE`) | Stores delivery info, `subtotal`, `coupon_code`, `discount_amount`, `tax_amount`, `delivery_fee`, `total_amount`, `payment_method`, `status`, `refund_status`, `refund_destination`, `refund_initiated_at` |
| `kitchen_orderitem` | `id` | `order_id` (`FK` $\rightarrow$ `kitchen_order`), `menu_item_id` (`FK`, `SET NULL`) | Line-item snapshot (`item_name`, `price`, `quantity`, `subtotal`) preserving historical invoice accuracy |
| `kitchen_kitchenfile` | `id` | `uploaded_by_id` (`FK` $\rightarrow$ `auth_user`) | Stores uploaded operational files & audit reports in `media/kitchen_files/` |
| `kitchen_wishlistitem` | `id` | `user_id`, `menu_item_id` (`UNIQUE(user, menu_item)`) | Stores customer favorite dishes |
| `kitchen_coupon` | `id` | `code` (`UNIQUE`) | Stores promo codes, discount %, min order, and first-order-only rules |
| `kitchen_dishreview` | `id` | `user_id`, `menu_item_id` (`UNIQUE(user, menu_item)`) | Stores verified customer ratings (1–5) and review comments |

### 4.3 Normalization & Integrity
* **1NF:** Atomic attributes only; order line items are separated into `kitchen_orderitem`.
* **2NF:** All non-key columns depend fully on their respective primary keys.
* **3NF:** Zero transitive dependencies — categories (`kitchen_category`) and user extensions (`kitchen_userprofile`) are isolated into dedicated tables, and `kitchen_orderitem` snapshots unit prices at purchase time.
* **Indexing:** Performance indexes (`idx_order_customer`, `idx_order_status`, `idx_menuitem_category`, `idx_orderitem_order`) accelerate dashboard aggregations and order lookups.

### 4.4 End-to-End Backend Workflows
1. **Order Placement & Email Pipeline (`payment_checkout_view`):**
   * Validates cart availability $\rightarrow$ computes coupon discount (`_validate_and_compute_coupon`) $\rightarrow$ computes 5% GST (`CGST 2.5% + SGST 2.5%`) + ₹30.00 delivery fee $\rightarrow$ atomically creates `Order` and `OrderItem` rows in SQLite3 $\rightarrow$ clears `request.session['cart']` and `coupon_code` $\rightarrow$ generates ReportLab Tax Invoice PDF in memory (`io.BytesIO`) $\rightarrow$ dispatches `EmailMultiAlternatives` via Gmail SMTP (`smtp.gmail.com:587`) with PDF attached.
2. **Live Order Tracking Pipeline (`sync_order_live_status`):**
   * Evaluates `(timezone.now() - order.created_at).total_seconds()` on page load, dashboard load, and `/orders/<id>/status-json/` polling, advancing `PENDING` $\rightarrow$ `PREPARING` $\rightarrow$ `READY` $\rightarrow$ `DELIVERED` without manual intervention.
3. **Cancellation & Refund Pipeline (`cancel_order_view` $\rightarrow$ `admin_initiate_refund_view`):**
   * Customer cancels `PENDING`/`PREPARING` order $\rightarrow$ Admin clicks **Initiate Refund** $\rightarrow$ backend routes `COD` to `Cloud Platter App Wallet` or `UPI`/`Card`/`NetBanking` to `Original Payment Method (...)`, stamps `refund_initiated_at`, and displays the 4–5 business day refund notice on the customer's Order Details page.

---

## 5. Key SQL Queries & Verification Summary

* **User Spending Aggregation (DBMS Inspector):**
  ```sql
  SELECT u.username, u.email, p.phone, COUNT(o.id) AS orders_placed,
         ROUND(COALESCE(SUM(o.total_amount), 0.00), 2) AS total_spent
  FROM auth_user u
  JOIN kitchen_userprofile p ON u.id = p.user_id
  LEFT JOIN kitchen_order o ON u.id = o.customer_id
  GROUP BY u.id;
  ```
* **Delivered Revenue Aggregation (Admin Dashboard):**
  ```sql
  SELECT ROUND(COALESCE(SUM(total_amount), 0.00), 2) AS delivered_revenue
  FROM kitchen_order WHERE status = 'DELIVERED';
  ```
* **Demo Credentials:** Admin (`admin` / `admin123`) | Customer (`customer_maya` / `cust123`).
* **Project Files:** [kitchen/models.py](file:///d:/cloud_kitchen/kitchen/models.py) | [kitchen/views.py](file:///d:/cloud_kitchen/kitchen/views.py) | [kitchen/utils.py](file:///d:/cloud_kitchen/kitchen/utils.py) | [sql/schema.sql](file:///d:/cloud_kitchen/sql/schema.sql) | [sql/queries.sql](file:///d:/cloud_kitchen/sql/queries.sql).
