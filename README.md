# 🍽️ CampusBite — Canteen Pre-Order Management System

A full-stack Python & Streamlit web application backed by SQLite (`canteen.db`) that enables college students to browse campus menus, pre-order meals online, and skip canteen queues while giving canteen administrators full menu management, order status tracking, and daily sales analytics.

---

## 📋 Table of Contents
1. [Project Objective](#project-objective)
2. [Technology Stack](#technology-stack)
3. [Project Folder Structure](#project-folder-structure)
4. [Database Design (`canteen.db`)](#database-design-canteendb)
5. [Features Implemented](#features-implemented)
6. [Windows Setup & Execution Commands (VS Code)](#windows-setup--execution-commands-vs-code)
7. [Git & GitHub Setup Instructions](#git--github-setup-instructions)
8. [Testing Documentation](#testing-documentation)
9. [Project Demonstration Guide](#project-demonstration-guide)
10. [How AI Tools Were Used During Development](#how-ai-tools-were-used-during-development)

---

## 🎯 Project Objective
College canteens experience heavy rush during short break intervals, leading to long queues and delays. **CampusBite** solves this by letting students pre-order food from their phone or laptop, receive an instant Order ID, and track preparation status in real time—while canteen staff manage the menu, process orders, and inspect daily revenue from a unified dashboard.

---

## 🛠️ Technology Stack
- **Language:** Python 3.12+
- **Frontend / UI:** Streamlit
- **Data Processing & Charts:** Pandas & Streamlit / Altair native charts
- **Database:** SQLite (`canteen.db`)
- **Virtual Environment:** Python `venv`
- **IDE:** Visual Studio Code (VS Code)
- **Version Control & Hosting:** Git & GitHub

---

## 📁 Project Folder Structure

```text
canteen-preorder-system/
│
├── app.py                     # Main entry point & role-aware Home Dashboard
├── auth.py                    # Separate Student & Admin authentication (PBKDF2)
├── database.py                # SQLite schema, CRUD, validation & analytics
├── ui_utils.py                # Shared CSS theme, RBAC guards & card helpers
├── requirements.txt           # Python dependencies
├── README.md                  # Documentation & setup guide
├── .gitignore                 # Git ignore rules
├── canteen.db                 # SQLite database file
│
├── .streamlit/
│   └── config.toml            # Canteen-themed Streamlit palette
│
├── pages/
│   ├── 0_User_Login.py        # Separate Student / User Login & Registration
│   ├── 1_Food_Menu.py         # Menu browsing & Admin menu CRUD
│   ├── 2_Place_Order.py       # Shopping cart, validation & checkout
│   ├── 3_My_Orders.py         # Student order tracking & history
│   ├── 4_Admin_Orders.py      # Admin order queue & status updates
│   ├── 5_Sales_Report.py      # Daily sales metrics, charts & history
│   └── 6_Admin_Login.py       # Separate Canteen Administrator Login
│
├── tests/
│   └── test_canteen.py        # Automated unit & UI smoke tests
│
└── assets/
    └── logo.png               # CampusBite Canteen logo
```

---

## 🗄️ Database Design (`canteen.db`)

The SQLite database uses three relational tables with Foreign Key enforcement (`PRAGMA foreign_keys = ON;`):

1. **`menu_items`**
   - `item_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `item_name` (`TEXT NOT NULL`)
   - `category` (`TEXT NOT NULL`)
   - `price` (`REAL NOT NULL`, `CHECK (price > 0)`)
   - `availability` (`INTEGER DEFAULT 1`, `CHECK (availability IN (0, 1))`)

2. **`orders`**
   - `order_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `customer_name` (`TEXT NOT NULL`)
   - `usn` (`TEXT NOT NULL`)
   - `order_date` (`TIMESTAMP DEFAULT CURRENT_TIMESTAMP`)
   - `total_amount` (`REAL NOT NULL`, `CHECK (total_amount >= 0)`)
   - `status` (`TEXT DEFAULT 'Pending'`, allowed: `Pending`, `Preparing`, `Ready for Pickup`, `Completed`, `Cancelled`)

3. **`order_items`**
   - `order_item_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `order_id` (`INTEGER NOT NULL`, Foreign Key → `orders(order_id)` `ON DELETE CASCADE`)
   - `item_id` (`INTEGER NOT NULL`, Foreign Key → `menu_items(item_id)` `ON DELETE RESTRICT`)
   - `quantity` (`INTEGER NOT NULL`, `CHECK (quantity > 0)`)
   - `item_price` (`REAL NOT NULL`, `CHECK (item_price >= 0)`)

---

## ✨ Features Implemented
- **Separate Student & Admin Authentication (`auth.py`, `0_User_Login.py`, `6_Admin_Login.py`)**: Dedicated Student Sign-In / Sign-Up portal (with salted PBKDF2 password hashing) and separate Canteen Administrator Login portal with role-based navigation and protected routes.
  - Students register their own account with Name, USN, and password via **New Student Sign Up**, then sign in anytime.
  - Administrators sign in via **Admin Login** (configurable via `CANTEEN_ADMIN_USERNAME` and `CANTEEN_ADMIN_PASSWORD` environment variables).
- **Home Dashboard (`app.py`)**: Role-aware dashboard with live queue wait-time estimator, student order summary or admin daily KPIs (orders today, sales today in ₹, pending & completed orders), menu overview, and quick navigation.
- **Food Menu Management (`1_Food_Menu.py`)**: Search by food name, filter by category and availability, view food cards with `🔥 Popular` badges, add new items, edit details, toggle availability, and safely delete unreferenced items.
- **Food Ordering & Cart (`2_Place_Order.py`)**: Multi-item shopping cart with live item subtotals, automatic grand total calculation in ₹, live queue wait estimate, USN & customer name validation, prevention of zero/negative quantities and unavailable items, atomic DB insertion, instant Order ID confirmation, and downloadable `.txt` token receipt.
- **My Orders (`3_My_Orders.py`)**: Track orders by USN or Order ID with live status badges, progress indicators, itemized breakdowns, downloadable `.txt` receipt, and **One-Click Reorder** (reloads cart using live availability and current prices).
- **Admin Order Management (`4_Admin_Orders.py`)**: Filter/search all placed orders, advance statuses with one-click quick action buttons (`Start Preparing`, `Mark Ready`, `Mark Completed`), or choose any status (`Pending`, `Preparing`, `Ready for Pickup`, `Completed`, `Cancelled`).
- **Daily Sales Report (`5_Sales_Report.py`)**: Date-selectable sales metrics, 14-day sales trend chart, category sales chart, top-selling items, complete order history, and CSV export (`Export Daily Orders` & `Export Complete Order History`).

### 🚀 Enhancements Implemented on `feature/order-enhancement`
- Live kitchen queue counter & estimated pickup wait time (`~mins`)
- Dynamic `🔥 Popular` best-seller badges on top-ordered dishes
- Downloadable printable pickup token & itemized receipt (`.txt`)
- One-click **Reorder** from My Orders with automatic live availability & price checks
- One-click Admin workflow progression buttons & CSV sales exports

---

## 💻 Windows Setup & Execution Commands (VS Code)

Open the project folder in **VS Code**, open the **PowerShell Terminal** (`Ctrl + ~`), and run:

```powershell
# 1. Navigate into the project directory
cd canteen-preorder-system

# 2. Create Python virtual environment
py -3.12 -m venv venv
# (or `python -m venv venv` if Python 3.12 is your default python)

# 3. Activate virtual environment in PowerShell
.\venv\Scripts\Activate.ps1

# If PowerShell blocks script activation, run once:
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 4. Install dependencies
pip install -r requirements.txt

# 5. Initialize SQLite database (optional; app.py also initializes automatically)
python -c "import database; database.init_db()"

# 6. Run the Streamlit web application
streamlit run app.py
```

The application will open automatically in your default browser at `http://localhost:8501`.

---

## 🌿 Git & GitHub Setup Instructions

Run these commands inside `canteen-preorder-system/`:

```powershell
# Initialize repository and commit initial working codebase
git init
git add .
git commit -m "Initial project setup"

# Create and switch to the feature branch
git branch feature/order-enhancement
git checkout feature/order-enhancement

# After making enhancements, stage and commit
git add .
git commit -m "Add order enhancement"

# Link your GitHub repository (replace YOUR-USERNAME and YOUR-REPO)
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPO.git

# Push the feature branch to GitHub
git push -u origin feature/order-enhancement
```

---

## 🧪 Testing Documentation

Run the automated test suite (covers all 10 mandatory test scenarios plus Streamlit page render smoke tests):

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Verified Test Scenarios
1. **Add new food item** — validates duplicate prevention, positive price, and persistence in `menu_items`.
2. **Display food menu** — verifies category grouping, name search, and availability filtering.
3. **Place single-item order** — confirms `orders` and `order_items` row creation and `Pending` default status.
4. **Place multi-item order** — stores multiple `order_items` linked via `order_id` foreign key.
5. **Verify total calculation** — confirms server-side subtotal and `total_amount` match authoritative menu prices.
6. **Update order status** — progresses across `Pending → Preparing → Ready for Pickup → Completed` and rejects invalid statuses.
7. **Check daily orders** — verifies accurate local-date filtering (`DATE(order_date, 'localtime')`).
8. **Verify daily sales** — confirms revenue totals exclude `Cancelled` orders.
9. **Attempt to order unavailable food** — blocked in both UI and `database.place_order()`.
10. **Validate incorrect customer information** — rejects malformed names, invalid USNs, zero/negative quantities, and empty carts.

---

## 🎤 Project Demonstration Guide
1. **Start at Home Dashboard (`app.py`)** — Show daily KPIs and explain the architecture.
2. **Food Menu (`1_Food_Menu.py`)** — Search for `"Dosa"`, filter by `"Snacks"`, and add a new item under **Manage Menu (Admin)**.
3. **Place an Order (`2_Place_Order.py`)** — Show that an unavailable item (`Seasonal Fruit Bowl`) cannot be added; add 2–3 available items, adjust quantities in the cart, test invalid USN validation, then submit a valid USN (e.g., `1RV23CS001`) to get an Order ID.
4. **Admin Order Management (`4_Admin_Orders.py`)** — Locate the new order and advance its status from `Pending` to `Preparing` and `Ready for Pickup`.
5. **My Orders (`3_My_Orders.py`)** — Look up `1RV23CS001` to show the student's live updated order status.
6. **Daily Sales Report (`5_Sales_Report.py`)** — Show updated metrics, daily trend charts, top-selling items, and order history.

---

## 📸 Application Screenshots
Screenshots of the running application are stored in `assets/screenshots/`:
- `assets/screenshots/01_home_dashboard.png` — Home Dashboard & Live Queue Snapshot
- `assets/screenshots/02_food_menu.png` — Food Menu Cards, Search & Category Filters
- `assets/screenshots/03_place_order.png` — Multi-Item Ordering, Cart & Order Summary
- `assets/screenshots/04_my_orders.png` — Student Order Tracking, Receipt & Reorder
- `assets/screenshots/05_admin_orders.png` — Admin Order Management & Status Controls
- `assets/screenshots/06_sales_report.png` — Daily Sales Metrics, Charts & CSV Export

---

## 🤖 How AI Tools Were Used During Development
AI-assisted software engineering practices were applied systematically across every phase:
- **Requirement Analysis & Architecture:** Structured the six functional requirements into modular database, UI helper, and multipage Streamlit components.
- **Database Schema & Constraints:** Designed normalized SQLite tables (`menu_items`, `orders`, `order_items`) with `CHECK` constraints, `PRAGMA foreign_keys = ON`, and atomic order transactions.
- **Input Validation & Error Handling:** Implemented regex-based USN/name validation, live availability verification inside order transactions, and safe delete protection for ordered items.
- **UI/UX Design & Asset Creation:** Generated a custom canteen logo (`assets/logo.png`) and styled responsive food cards, rupee (`₹`) formatting, and status badges.
- **Automated Testing & Debugging:** Built `unittest` + Streamlit `AppTest` verification scripts to validate business rules and page rendering automatically.
