# Smart Food Waste Tracking and Analysis System (WasteZero)

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![Flask 3.x](https://img.shields.io/badge/Framework-Flask%203.x-green.svg)](https://flask.palletsprojects.com/)
[![Scikit-Learn ML](https://img.shields.io/badge/Machine%20Learning-Scikit--Learn-orange.svg)](https://scikit-learn.org/)
[![Database](https://img.shields.io/badge/Database-MySQL%20%2F%20SQLite-blueviolet.svg)](https://www.sqlalchemy.org/)

An enterprise-ready, intelligent web application designed for **college canteens, university cafeterias, and institutional food courts** to monitor, record, analyze, and predict daily food wastage. The system transforms operational kitchen logs into actionable insights, helping administrators minimize unnecessary preparation, eliminate financial losses, and promote campus sustainability.

---

## 1. System Architecture & Tech Stack

```
Smart Food Waste Tracker/
├── app.py                      # Flask Application, Routes, REST APIs & Session Handlers
├── config.py                   # Configuration (MySQL / SQLite Dual Engine, Constants)
├── models.py                   # SQLAlchemy ORM Models (Users, Categories, Items, Logs, Predictions)
├── analytics_engine.py         # Pandas & NumPy Analytics, Pattern Identification Engine
├── ml_engine.py                # Scikit-learn Machine Learning Regressor & Risk Classifier
├── seed_data.py                # Database Seeder (2,000+ realistic historical records across 90 days)
├── test_app.py                 # Automated Unit & Integration Test Suite (100% pass)
├── requirements.txt            # Python Dependencies
├── static/
│   ├── css/style.css           # Modern Responsive Styling, Custom Theme & Print Styles
│   └── js/                     # Modular JavaScript components
└── templates/
    ├── base.html               # Base layout with sidebar, navbar & 1-click role switcher
    ├── dashboard.html          # Executive & Canteen KPI Dashboard with 5 interactive Chart.js graphs
    ├── record_waste.html       # Daily Canteen Staff Food Recording Form with live audit calculator
    ├── analytics.html          # Pattern Identification & Root Cause Analysis (Plate vs Surplus)
    ├── predictions.html        # ML Food Requirement Forecasting with safety buffer & risk rating
    ├── recommendations.html    # Actionable Smart Recommendations Board & Potential Savings
    ├── reports.html            # Executive Sustainability Scorecard (A+ to D rating, Printable/PDF)
    ├── menu.html               # Real-time Canteen Menu, Dishes & Custom Cost (₹/kg) Management
    ├── settings.html           # Settings & 1-Click Clean Slate (Purge Test Data for Live Usage)
    ├── leaderboard.html        # Inter-College Zero-Waste Sustainability Rankings
    ├── register_college.html   # Multi-College Self-Service Institutional Onboarding Portal
    └── login.html              # Authentication portal with 1-click demo login buttons
```

### Technology Stack:
- **Backend**: Python 3 (Flask 3.1)
- **Database**: Dual-engine support for **MySQL** (via `PyMySQL` and `SQLAlchemy`) with zero-configuration fallback to **SQLite** (`food_waste.db`).
- **Data Analytics**: Python, **Pandas**, **NumPy**
- **Machine Learning**: **Scikit-learn** (`RandomForestRegressor`, `GradientBoostingClassifier`)
- **Frontend**: HTML5, **Bootstrap 5.3**, Modern CSS variables, Font Awesome 6.5
- **Interactive Visualizations**: **Chart.js 4.4** (Timeline Area chart, Doughnut chart, Grouped Bar charts, Horizontal Bar chart, Weekday Distribution)

---

## 2. Core Features Breakdown

### A. Food Waste Recording (Staff Portal)
- **Granular Quantities**: Record quantity prepared, served, plate scraps, and total wasted.
- **Dual Units**: Seamlessly enter quantities in **Kilograms (kg)** or **Grams (g)** with automatic uniform conversion to kg.
- **Categorization & Items**: Supports 6 core canteen categories (*Rice & Biryani, Breads/Chapati, Curries, Snacks, Beverages, Desserts*) with dish-specific costs per kg.
- **Meal Sessions**: Supports 4 canonical daily sessions: `Breakfast` (07:30 - 09:30), `Lunch` (12:00 - 14:30), `Snacks` (16:30 - 18:00), and `Dinner` (19:30 - 21:30).
- **Live Real-time Calculator**: Dynamically computes kitchen surplus unserved food, plate scrapings, net consumption, and wastage percentage as staff type.
- **Root Cause Tagging**: Assign operational reasons (*Over-preparation, Low Student Attendance, Recipe/Taste Feedback, Weather/Rain, Normal Fluctuation*).

### B. Dashboard & Data Visualizations
- **6 Top KPI Cards**:
  1. *Total Food Prepared* (kg)
  2. *Total Food Consumed* (kg) & Consumption Efficiency %
  3. *Total Food Wasted* (kg) & Color-coded Wastage Rate %
  4. *Monetary Loss* (INR ₹)
  5. *Carbon Footprint* (kg CO₂e greenhouse gas emissions)
  6. *Kitchen Surplus vs Plate Waste* breakdown
- **5 Interactive Chart.js Graphs**:
  - **Daily Timeline**: Area/line comparison of Prepared vs Consumed vs Wasted over 7, 30, or 90 days.
  - **Category Breakdown**: Doughnut chart showing % waste volume by food category.
  - **Meal Session Comparison**: Grouped bar chart comparing Breakfast, Lunch, Snacks, Dinner.
  - **Top Wasted Dishes**: Horizontal bar chart of top 8 waste-heavy dishes with cost impact tooltips.
  - **Day-of-Week Distribution**: Bar chart comparing Monday through Sunday waste averages.
- **Quick Filters**: Instant 7-Day, 30-Day, and 90-Day period filters.

### C. Pattern Identification & Root Cause Analysis
- **Chronic High-Waste Item Detector**: Automatically flags dishes with an average wastage rate exceeding 18-20% over recent audits.
- **Peak Day & Session Misalignment**: Highlights specific combinations (e.g., *Friday Dinners* experiencing 30%+ drop due to students leaving campus for weekends; *Monday Lunch Rice* over-estimation).
- **Source Diagnosis (Kitchen Surplus vs Plate Scrapings)**:
  - When **Kitchen Surplus > 55%**: Diagnoses kitchen over-preparation and recommends phased cooking batches.
  - When **Plate Scrapings > 45%**: Diagnoses portion sizing issues and recommends smaller standard ladles with free seconds.

### D. Machine Learning Predictive Analysis
- **Algorithm**: Multi-factor `RandomForestRegressor` trained on historical student turnouts, days of week, session encodings, food items, and seasonality.
- **Model Performance**:
  - **R² Score**: `0.976` (97.6% of consumption variance accurately modeled)
  - **Mean Absolute Error (MAE)**: `±1.95 kg`
  - **Trained Samples**: `2,054` real-world simulated canteen meal shifts
- **Interactive Requirement Calculator**:
  - Select Target Date, Meal Session, Dish, and Expected Attendance.
  - Select Safety Buffer (*4% Tight, 6% Standard, 8% Comfort, 12% Conservative*).
  - Outputs: **Recommended Kitchen Preparation Quota (kg)**, **Expected Consumption (kg)**, **Risk Rating (Low / Medium / High)**, and **Projected Savings (kg and ₹)**.
- **Save to Kitchen Production Plan**: 1-click button to register predictions into the official canteen cooking schedule.
- **Live Retrain Button**: Re-trains the model on demand whenever new records are added.

### E. Actionable Smart Recommendations Engine
- Generates evidence-backed recommendations with quantified savings:
  - *"Reduce Steamed Rice Batch Size on Mondays: Saves ~15 kg/week (₹675/week)"*
  - *"Audit Friday Dinner Turnout: Recalibrate headcount from 350 to 240, saving 22.5 kg (₹1,850/week)"*
  - *"Switch to 120g portion ladles for curries to curtail plate leftovers"*
- Action items include an **"Implemented / Archive"** toggle to track operational follow-through.

### F. Executive Reports & Sustainability Scorecard
- **Canteen Sustainability Rating**: Institutional score from **A+** (World-class, <8% waste) to **D** (Critical, >22% waste).
- **Environmental Metrics**: Total carbon footprint (kg CO₂e) and embedded water footprint (liters).
- **Export & Print**: Clean printable layout (`window.print()`) and 1-click **Export Raw CSV** (`/export/waste-logs.csv`).

---

## 3. User Roles & Access

The application includes built-in role perspectives with an instant **1-Click Role Switcher** in the navigation bar:

| Role | Target User | Capabilities | Pre-configured Demo Login |
| :--- | :--- | :--- | :--- |
| **Administrator** | Canteen Director / Chief Warden | Complete system control: Dashboard, analytics, model retraining, user management, and exports. | `admin@canteen.edu` / `admin123` |
| **Canteen Staff** | Kitchen Supervisor / Head Chef | Daily food waste recording form, quick kg/g converter, live preview, today's meal logs. | `staff@canteen.edu` / `staff123` |
| **Management** | Dean of Student Affairs / Finance | Executive summary, ESG sustainability scorecard, financial loss tracking, and printable reports. | `management@canteen.edu` / `manage123` |

---

## 4. Setup and Execution Instructions

### Prerequisites
- Python 3.10, 3.11, 3.12, or 3.13 installed.
- (Optional) MySQL Server 8.0+ if using MySQL.

### Step 1: Install Dependencies
Open a terminal in the project directory and install the packages:
```bash
pip install -r requirements.txt
```
*(On Windows systems with Python launcher, you can run `py -m pip install -r requirements.txt`)*

### Step 2: Database Configuration

#### Option A: Instant Out-of-the-Box Mode (Default SQLite)
No setup required! The app defaults to a local SQLite database (`food_waste.db`). It will automatically create and connect to it.

#### Option B: Connect to MySQL
To use MySQL, set the following environment variables or create a `.env` file:
```bash
# Set USE_MYSQL=true
set USE_MYSQL=true
set MYSQL_HOST=localhost
set MYSQL_PORT=3306
set MYSQL_USER=root
set MYSQL_PASSWORD=your_mysql_password
set MYSQL_DB=food_waste_tracker
```
*(Ensure the database `food_waste_tracker` exists on your MySQL server: `CREATE DATABASE food_waste_tracker;`)*

### Step 3: Seed Database & Train ML Models
Seed the database with 2,000+ realistic canteen records across 90 days and train the Random Forest predictor:
```bash
py seed_data.py
```
*(Or `python seed_data.py`)*

Output:
```
Creating database tables...
Seeding Users...
Seeding Food Categories and Items...
Generating 90 days of realistic canteen waste records...
Successfully seeded 2054 daily food waste records!
Training Machine Learning Model with seeded data...
ML Model Training Result: {'status': 'success', 'metrics': {'mae_kg': 1.95, 'r2_score': 0.976, ...}}
Database Seeding Completed Successfully!
```

### Step 4: Run the Application
Start the Flask web application:
```bash
py app.py
```
*(Or `python app.py`)*

Access the application in your web browser:
👉 **`http://localhost:5000`** (or `http://127.0.0.1:5000`)

---

## 5. Verification & Testing

The project includes an automated test suite (`test_app.py`) verifying database integrity, HTTP routes, ML model inference, record creation, calculations, and CSV export.

Run the test suite:
```bash
py test_app.py
```

Expected Result:
```
........
----------------------------------------------------------------------
Ran 8 tests in 1.830s

OK
[PASS] Database verified: 2054 waste logs, 21 items, 3 users.
[PASS] Dashboard route working.
[PASS] Analytics route working.
[PASS] Predictions route working.
[PASS] ML inference: Steamed White Rice -> Recommended Prep: 58.8 kg, Risk: High
[PASS] Waste record submission and calculation verified.
[PASS] CSV export functioning.
[PASS] Reports and Recommendations routes working.
```

---

## 7. Multi-College SaaS & Inter-Campus Leaderboard

The system supports **multiple colleges and universities** operating on a single centralized platform with strict data isolation:
- **Campus Self-Onboarding (`/register-college`)**: Any college canteen director can register their institution (Name, Campus Code, City, Admin Login). The platform immediately initializes their campus with its own dedicated database scope, default menus, and settings.
- **Campus Switcher in Navbar**: Staff and administrators can seamlessly view their specific canteen or switch between participating institutions.
- **Inter-College Zero-Waste Leaderboard (`/leaderboard`)**: Ranks all registered institutions on monthly food waste minimization, showcasing campus sustainability letter grades (**A+** to **D**) for NAAC and NIRF green audits.

---

## 8. Transitioning to Real-Time Live Canteen Usage

When you are ready to use this in your actual college canteen or cafeteria:
1. **Purge Test Records**: Navigate to **Settings & Reset** (`/settings`) and click **"Purge Test Records (Start Clean Slate)"**. This wipes all simulated records while leaving your dishes, categories, and logins intact.
2. **Configure Your Actual Menu & Prices**: Navigate to **Menu & Dishes** (`/menu`). Add your actual daily dishes, food categories, and true ingredient purchase costs per kilogram (₹/kg).
3. **Daily Staff Workflow**:
   - Kitchen staff opens the app after each meal period.
   - The app automatically detects the live meal shift (Breakfast, Lunch, Snacks, Dinner).
   - Enter prepared, served, and plate scrapings.
   - If a special dish was served that day, use the **"+ Quick Add Dish"** button directly on the recording screen.
4. **Automatic Machine Learning Transition**: As staff record 15+ real-world logs, the ML engine begins predicting your campus's unique student demand automatically.

---

## 8. Sustainable Development Goals (SDG Alignment)
This application directly addresses:
- **UN SDG 12.3**: Halve per capita global food waste at the retail and consumer levels and reduce food losses along production and supply chains.
- **UN SDG 13 (Climate Action)**: Reducing organic food waste prevents methane decomposition emissions in campus landfills.
