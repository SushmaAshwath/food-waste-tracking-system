import random
from datetime import datetime, timedelta, date
from app import create_app
from models import db, College, User, FoodCategory, FoodItem, WasteLog, SmartRecommendation
from ml_engine import MLEngine

def seed_database():
    app = create_app()
    with app.app_context():
        print("Creating database tables...")
        db.create_all()

        # Check if users already seeded
        if User.query.first():
            print("Database already contains data. Skipping re-seed.")
            return

        print("Seeding Colleges (Multi-Tenant)...")
        c1 = College(
            name='BMS Institute of Technology & Management',
            code='bmsit',
            city='Bengaluru',
            state='Karnataka',
            canteen_name='BMSIT Central Food Court',
            contact_email='canteen@bmsit.in'
        )
        c2 = College(
            name='R.V. College of Engineering',
            code='rvce',
            city='Bengaluru',
            state='Karnataka',
            canteen_name='RVCE Campus Cafeteria',
            contact_email='canteen@rvce.edu.in'
        )
        c3 = College(
            name='National Institute of Technology Karnataka',
            code='nitk',
            city='Surathkal',
            state='Karnataka',
            canteen_name='NITK Student Dining Hall',
            contact_email='canteen@nitk.edu.in'
        )
        db.session.add_all([c1, c2, c3])
        db.session.commit()

        print("Seeding Users...")
        admin = User(
            college_id=c1.id,
            username='admin',
            email='admin@canteen.edu',
            full_name='Prof. Rajesh Sharma (Admin)',
            role='admin'
        )
        admin.set_password('admin123')

        staff = User(
            college_id=c1.id,
            username='staff',
            email='staff@canteen.edu',
            full_name='Ramesh Kumar (Kitchen Supervisor)',
            role='staff'
        )
        staff.set_password('staff123')

        mgmt = User(
            college_id=c1.id,
            username='management',
            email='management@canteen.edu',
            full_name='Dr. Sunita Rao (Dean / Management)',
            role='management'
        )
        mgmt.set_password('manage123')

        db.session.add_all([admin, staff, mgmt])
        db.session.commit()

        print("Seeding Food Categories and Items...")
        categories_data = [
            {
                'name': 'Rice & Biryani',
                'description': 'Main staple rice dishes, biryanis and pulaos',
                'icon': 'bowl-rice',
                'items': [
                    {'name': 'Steamed White Rice', 'cost': 45.0, 'portion': 180.0},
                    {'name': 'Veg Biryani', 'cost': 110.0, 'portion': 220.0},
                    {'name': 'Jeera Rice', 'cost': 65.0, 'portion': 180.0},
                    {'name': 'Curd Rice', 'cost': 55.0, 'portion': 150.0}
                ]
            },
            {
                'name': 'Breads / Chapati',
                'description': 'Indian flatbreads, chapatis, rotis and pooris',
                'icon': 'bread-slice',
                'items': [
                    {'name': 'Wheat Chapati / Roti', 'cost': 60.0, 'portion': 120.0},
                    {'name': 'Poori', 'cost': 75.0, 'portion': 140.0},
                    {'name': 'Aloo Paratha', 'cost': 85.0, 'portion': 160.0}
                ]
            },
            {
                'name': 'Curries & Gravies',
                'description': 'Lentils, paneer, and vegetable gravies',
                'icon': 'fire-burner',
                'items': [
                    {'name': 'Dal Tadka / Fry', 'cost': 70.0, 'portion': 150.0},
                    {'name': 'Paneer Butter Masala', 'cost': 160.0, 'portion': 160.0},
                    {'name': 'Mixed Veg Curry', 'cost': 80.0, 'portion': 150.0},
                    {'name': 'Sambar & Rasam', 'cost': 50.0, 'portion': 140.0},
                    {'name': 'Chole Masala', 'cost': 90.0, 'portion': 150.0}
                ]
            },
            {
                'name': 'Snacks & Fast Food',
                'description': 'Evening tea snacks and quick bites',
                'icon': 'cookie-bite',
                'items': [
                    {'name': 'Samosa with Chutney', 'cost': 95.0, 'portion': 120.0},
                    {'name': 'Veg Cutlet', 'cost': 110.0, 'portion': 110.0},
                    {'name': 'Idli & Medu Vada', 'cost': 70.0, 'portion': 160.0},
                    {'name': 'Bread Pakoda', 'cost': 85.0, 'portion': 130.0}
                ]
            },
            {
                'name': 'Beverages',
                'description': 'Hot tea, coffee and cold drinks',
                'icon': 'mug-hot',
                'items': [
                    {'name': 'Masala Tea', 'cost': 40.0, 'portion': 120.0},
                    {'name': 'Filter Coffee', 'cost': 50.0, 'portion': 120.0},
                    {'name': 'Spiced Butter Milk', 'cost': 35.0, 'portion': 180.0}
                ]
            },
            {
                'name': 'Desserts',
                'description': 'Sweet dishes and treats',
                'icon': 'ice-cream',
                'items': [
                    {'name': 'Gulab Jamun', 'cost': 180.0, 'portion': 100.0},
                    {'name': 'Semiya Kheer', 'cost': 120.0, 'portion': 120.0}
                ]
            }
        ]

        food_item_dict = {}
        for cat_info in categories_data:
            cat = FoodCategory(
                name=cat_info['name'],
                description=cat_info['description'],
                icon=cat_info['icon']
            )
            db.session.add(cat)
            db.session.flush()

            for it in cat_info['items']:
                item = FoodItem(
                    college_id=c1.id,
                    category_id=cat.id,
                    name=it['name'],
                    avg_cost_per_kg=it['cost'],
                    standard_portion_grams=it['portion'],
                    is_active=True
                )
                db.session.add(item)
                db.session.flush()
                food_item_dict[it['name']] = item

        db.session.commit()

        print("Generating 90 days of realistic canteen waste records...")
        random.seed(42)  # Deterministic seed for reproducible testing
        today = date.today()
        start_date = today - timedelta(days=90)

        # Mapping of meal sessions to typical menu offerings
        session_menus = {
            'Breakfast': ['Poori', 'Idli & Medu Vada', 'Aloo Paratha', 'Sambar & Rasam', 'Masala Tea', 'Filter Coffee'],
            'Lunch': ['Steamed White Rice', 'Wheat Chapati / Roti', 'Dal Tadka / Fry', 'Paneer Butter Masala', 'Mixed Veg Curry', 'Curd Rice', 'Spiced Butter Milk'],
            'Snacks': ['Samosa with Chutney', 'Veg Cutlet', 'Bread Pakoda', 'Masala Tea', 'Filter Coffee'],
            'Dinner': ['Wheat Chapati / Roti', 'Steamed White Rice', 'Dal Tadka / Fry', 'Chole Masala', 'Veg Biryani', 'Gulab Jamun']
        }

        # Menu day variations: Biryani on Wednesday and Sunday
        waste_reasons = [
            'Over-preparation', 'Over-preparation', 'Low Attendance',
            'Recipe / Taste Feedback', 'Weather / Rain Drop', 'Normal Fluctuation', 'Normal Fluctuation'
        ]

        logs_to_insert = []
        curr = start_date

        while curr <= today:
            day_of_week = curr.weekday()  # 0=Monday, 4=Friday, 5=Sat, 6=Sun
            is_weekend = day_of_week in [5, 6]
            is_friday = (day_of_week == 4)

            # Campus attendance varies by day
            if is_weekend:
                base_attendance = random.randint(180, 260)
            elif is_friday:
                base_attendance = random.randint(310, 370)
            else:
                base_attendance = random.randint(380, 480)

            for session, items in session_menus.items():
                # Attendance adjustment by session
                if session == 'Breakfast':
                    att = int(base_attendance * random.uniform(0.70, 0.85))
                elif session == 'Lunch':
                    att = int(base_attendance * random.uniform(0.95, 1.05))
                elif session == 'Snacks':
                    att = int(base_attendance * random.uniform(0.55, 0.70))
                else: # Dinner
                    # Friday dinner has lower attendance due to weekend weekend departures
                    factor = 0.55 if is_friday else (0.75 if is_weekend else 0.90)
                    att = int(base_attendance * random.uniform(factor - 0.05, factor + 0.05))

                # Special condition: Veg Biryani only served on Wed and Sun dinner or lunch
                current_items = list(items)
                if 'Veg Biryani' in current_items and curr.weekday() not in [2, 6]:
                    current_items.remove('Veg Biryani')
                if 'Gulab Jamun' in current_items and curr.weekday() not in [2, 6]:
                    current_items.remove('Gulab Jamun')

                for item_name in current_items:
                    if item_name not in food_item_dict:
                        continue
                    item_obj = food_item_dict[item_name]

                    # Standard ideal requirement = (att * portion_grams) / 1000
                    ideal_req_kg = (att * item_obj.standard_portion_grams) / 1000.0

                    # Canteens typically over-prepare by 10% to 35%
                    # Inject realistic patterns:
                    # 1. Steamed Rice on Monday lunch has higher overprep (~30%)
                    # 2. Friday dinner has higher waste (~25%)
                    # 3. Wheat Chapati has consistent 18-22% waste
                    overprep_factor = random.uniform(1.10, 1.25)

                    if item_name == 'Steamed White Rice' and day_of_week == 0:  # Monday
                        overprep_factor = random.uniform(1.25, 1.38)
                    elif is_friday and session == 'Dinner':
                        overprep_factor = random.uniform(1.22, 1.35)
                    elif item_name == 'Wheat Chapati / Roti':
                        overprep_factor = random.uniform(1.18, 1.30)
                    elif item_name == 'Veg Biryani':
                        # High demand item, lower waste rate
                        overprep_factor = random.uniform(1.05, 1.15)

                    prepared_kg = round(ideal_req_kg * overprep_factor, 1)

                    # Actual consumption is ideal_req +- random variation
                    consumed_kg = round(min(prepared_kg * random.uniform(0.72, 0.94), ideal_req_kg * random.uniform(0.85, 1.02)), 1)
                    if consumed_kg > prepared_kg:
                        consumed_kg = round(prepared_kg * 0.95, 1)

                    wasted_kg = round(prepared_kg - consumed_kg, 1)
                    if wasted_kg < 0.5:
                        wasted_kg = 0.5
                        consumed_kg = round(prepared_kg - wasted_kg, 1)

                    # Split waste into kitchen surplus vs plate leftovers
                    # Snacks and chapatis have higher plate waste, rice often has higher surplus
                    if item_name in ['Wheat Chapati / Roti', 'Samosa with Chutney', 'Bread Pakoda']:
                        plate_waste_kg = round(wasted_kg * random.uniform(0.55, 0.75), 1)
                    else:
                        plate_waste_kg = round(wasted_kg * random.uniform(0.30, 0.45), 1)

                    production_waste_kg = round(max(0.0, wasted_kg - plate_waste_kg), 1)
                    served_kg = round(consumed_kg + plate_waste_kg, 1)

                    waste_pct = round((wasted_kg / prepared_kg * 100), 1)
                    cost_loss = round(wasted_kg * item_obj.avg_cost_per_kg, 2)
                    co2_loss = round(wasted_kg * 2.5, 2)

                    # Assign waste reason
                    if waste_pct > 22.0:
                        reason = 'Low Attendance' if is_friday else 'Over-preparation'
                    elif plate_waste_kg > production_waste_kg:
                        reason = 'Portion / Recipe Feedback'
                    else:
                        reason = random.choice(waste_reasons)

                    log = WasteLog(
                        college_id=c1.id,
                        log_date=curr,
                        meal_session=session,
                        food_item_id=item_obj.id,
                        prepared_kg=prepared_kg,
                        served_kg=served_kg,
                        consumed_kg=consumed_kg,
                        wasted_kg=wasted_kg,
                        production_waste_kg=production_waste_kg,
                        plate_waste_kg=plate_waste_kg,
                        waste_percentage=waste_pct,
                        cost_loss=cost_loss,
                        co2_loss=co2_loss,
                        attendance=att,
                        waste_reason=reason,
                        notes=f"Logged during daily {session} audit",
                        recorded_by_id=staff.id
                    )
                    logs_to_insert.append(log)

            curr += timedelta(days=1)

        db.session.bulk_save_objects(logs_to_insert)
        db.session.commit()
        print(f"Successfully seeded {len(logs_to_insert)} daily food waste records!")

        # Pre-seed initial Smart Recommendations
        recs = [
            SmartRecommendation(
                title='Reduce Steamed Rice Batch Size on Mondays',
                message='Steamed Rice consistently shows 24.8% waste during Monday lunch sessions. Reducing initial batch preparation by 15 kg will save ~₹1,850 per week.',
                category='Preparation Adjustment',
                severity='danger',
                potential_saving_kg=15.0,
                potential_saving_cost=675.0
            ),
            SmartRecommendation(
                title='Audit Friday Dinner Student Turnout',
                message='Dinner attendance drops by 32% on Fridays as students travel home for the weekend. Recalibrate dinner catering headcount from 350 to 240.',
                category='Menu Scheduling',
                severity='warning',
                potential_saving_kg=22.5,
                potential_saving_cost=1850.0
            ),
            SmartRecommendation(
                title='Switch to Standard 120g Portion Ladles for Dal & Curries',
                message='Plate waste accounts for 62% of curry wastage. Providing smaller default portions with free seconds will significantly reduce unconsumed leftovers.',
                category='Portion Control',
                severity='info',
                potential_saving_kg=8.5,
                potential_saving_cost=680.0
            ),
            SmartRecommendation(
                title='High Efficiency Observed for Veg Biryani',
                message='Veg Biryani exhibits a low 6.2% wastage rate and 93.8% consumption efficiency. Current preparation quantities match demand accurately.',
                category='Portion Control',
                severity='success',
                potential_saving_kg=2.0,
                potential_saving_cost=220.0
            )
        ]
        db.session.add_all(recs)
        db.session.commit()

        print("Training Machine Learning Model with seeded data...")
        res = MLEngine.train_models()
        print(f"ML Model Training Result: {res}")
        print("Database Seeding Completed Successfully!")

if __name__ == '__main__':
    seed_database()
