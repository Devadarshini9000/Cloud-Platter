# Cloud Platter: Role-Based Cloud Kitchen & Order Fulfillment System

A full-stack Web Technology (**HTML5, CSS3, JavaScript, Django**) and Database Management Systems (**SQLite3 Relational DB, SQL**) project tailored to academic project specifications.

---

## 👥 The 2 System Roles & Capabilities

### 1. Customer Roles:
* **Register & Sign In:** Secure account creation storing contact details, hashed password, and role in SQLite3.
* **Search & Filter:** Real-time dish search and category filtering with a vegetarian/non-vegetarian filter.
* **Cart Management (Session-based):** Add dishes to cart, adjust quantity (`+`, `-`, Remove), and view running cost totals.
* **Payment & Checkout Page:**
  * Displays pre-filled **Delivery Address** with the option to **edit** it for the order.
  * Itemized cost summary: **Subtotal**, **Tax & GST (5%)**, and **Cloud Delivery Charges (₹30.00)** resulting in the **Grand Total**.
  * Choose **Payment Method**: Cash on Delivery (COD), UPI / QR Code Scan, Credit/Debit Card, or Net Banking.
* **Download Invoice:** Auto-generates an official itemized PDF Tax Invoice using ReportLab upon order placement and from the order history.
* **Manage Profile:** View and update user details (First Name, Last Name, Email, Phone Number, Default Address) stored directly in SQLite3.
* **See Past Orders:** Track preparation stages (`Pending` $\rightarrow$ `Preparing` $\rightarrow$ `Ready` $\rightarrow$ `Delivered`) and view past receipts.

---

### 2. Admin Roles:
* **Manage Food Items (CRUD):**
  * **Create:** Add new items with cost, prep time, category, and dietary tags.
  * **Image Upload:** Upload high-resolution food photography for each item.
  * **Read:** Table view of all items with cost, thumbnail, and stock status.
  * **Update:** Edit pricing, description, preparation times, and dish photos.
  * **Delete:** Remove dishes with confirmation.
* **Notify Available vs Over (Out of Stock):** One-click toggle button on the Admin menu table to switch dish availability between **In Stock / Available** and **Over / Out of Stock**, immediately disabling customer checkout for unavailable items.
* **Manage Files (Upload & Download Hub):**
  * Upload operational documents, hygiene inspection reports, supplier bills, and menu brochures (PDF, DOCX, XLSX, Images, TXT).
  * Direct download/view links for all uploaded files.
  * Delete uploaded files with disk cleanup.
* **View Dashboard:** High-level metrics for Total Revenue, Total Orders, Active Dishes vs Over Dishes, Stored Users, and Recent Orders.
* **See User Details with Order History:** Dedicated DBMS inspector table showing all registered users (Name, Email, Phone, Address, Total Orders, Total Spent) with a "View Orders" button to inspect each user's complete order history.

---

## 🏆 Main Course Requirements Coverage

| # | Requirement | Implementation Details |
|---|---|---|
| **1** | **CRUD** | Full Create, Read, Update, Delete on Food Items (`MenuItem`), Categories, Manage Files (`KitchenFile`), and User Profile updates. |
| **2** | **Role-Based Login & Auth** | Dedicated `@role_required` decorator distinguishing between `Customer` and `Admin`. Custom portal dispatch on login. |
| **3** | **File Upload & Download** | Dish image uploads (`ImageField`), admin document management (`FileField`), ReportLab PDF invoice generation, and CSV sales exports. |
| **4** | **Sessions & Cookies** | Session-based shopping cart (`request.session['cart']`), last order session cache, and cookie tracking (`last_login_time`, `last_visit_time`) displayed in the top status bar. |
| **5** | **Store User Info in SQLite3** | Relational `auth_user` and `kitchen_userprofile` storing username, email, phone, address, and role in `db.sqlite3`. |

---

## 🔑 Pre-Seeded Evaluation Credentials

| Role | Username | Password | Features Accessible |
|---|---|---|---|
| **Admin** | `admin` | `admin123` | Dashboard, Food Items CRUD, Stock Toggle, File Manager, User Details & Order History |
| **Customer** | `customer_maya` | `cust123` | Menu, Search/Filter, Cart, Checkout with Tax/Delivery, PDF Invoice, Profile, Past Orders |

---

## 🚀 Running the Project

1. Navigate to the project directory:
   ```powershell
   cd d:\cloud_kitchen
   ```
2. Start the development server:
   ```powershell
   python manage.py runserver
   ```
3. Open in your browser:
   ```
   http://127.0.0.1:8000/
   ```

---

## 🗄️ Relational Database Files (For DBMS Submissions & Viva)
* [sql/schema.sql](file:///d:/cloud_kitchen/sql/schema.sql): Complete DDL table definitions, Primary Keys, Foreign Keys, `CHECK` constraints, and performance indexes for SQLite3.
* [sql/queries.sql](file:///d:/cloud_kitchen/sql/queries.sql): DML & DQL queries featuring user info queries, multi-table `JOIN`s, tax & delivery aggregations, and customer order history lookups.
