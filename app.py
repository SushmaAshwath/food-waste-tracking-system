import os
import csv
import io
from datetime import datetime, date, timedelta, timezone
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, jsonify, session, Response, make_response
)
from config import Config
from models import db, College, User, FoodCategory, FoodItem, WasteLog, PredictionRecord, SmartRecommendation
from analytics_engine import AnalyticsEngine
from ml_engine import MLEngine

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    def get_current_session():
        h = datetime.now().hour
        if 6 <= h < 11:
            return 'Breakfast'
        elif 11 <= h < 16:
            return 'Lunch'
        elif 16 <= h < 19:
            return 'Snacks'
        else:
            return 'Dinner'

    # Context processor to inject user, college, and current time in all templates
    @app.context_processor
    def inject_global_data():
        current_user = None
        user_role = session.get('role', 'admin')
        if 'user_id' in session:
            current_user = db.session.get(User, session['user_id'])

        # Resolve active college (Multi-tenant context)
        college_id = session.get('college_id')
        current_college = None
        if college_id:
            current_college = db.session.get(College, college_id)
        if not current_college:
            current_college = College.query.first()
            if current_college:
                session['college_id'] = current_college.id
                session['college_name'] = current_college.name
                session['college_code'] = current_college.code

        all_colleges = College.query.order_by(College.name).all()

        return {
            'current_user': current_user,
            'user_role': user_role,
            'current_college': current_college,
            'all_colleges': all_colleges,
            'today_date': date.today().strftime('%Y-%m-%d'),
            'current_shift': get_current_session(),
            'now': datetime.now()
        }

    # Auto-initialize SQLite tables on first request if using SQLite
    with app.app_context():
        try:
            db.create_all()
        except Exception as e:
            print(f"Database init info: {e}")

    # ==========================================
    # Authentication & Role Switcher Routes
    # ==========================================
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            email = request.form.get('email', '').strip()
            password = request.form.get('password', '').strip()

            user = User.query.filter_by(email=email).first()
            if user and user.check_password(password):
                session['user_id'] = user.id
                session['role'] = user.role
                session['username'] = user.username
                session['full_name'] = user.full_name
                flash(f'Welcome back, {user.full_name}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password. Please try again.', 'danger')

        return render_template('login.html')

    @app.route('/logout')
    def logout():
        session.clear()
        flash('You have been logged out successfully.', 'info')
        return redirect(url_for('login'))

    @app.route('/switch-role/<role>')
    def switch_role(role):
        """Allows instant role switching from the navigation bar for demonstration."""
        if role in ['admin', 'staff', 'management']:
            session['role'] = role
            user = User.query.filter_by(role=role).first()
            if user:
                session['user_id'] = user.id
                session['username'] = user.username
                session['full_name'] = user.full_name
            else:
                session['full_name'] = f"Demo {role.capitalize()}"
            flash(f"Switched role to {role.capitalize()} mode.", 'info')
        return redirect(request.referrer or url_for('dashboard'))

    @app.route('/switch-college/<int:college_id>')
    def switch_college(college_id):
        """Allows switching active college perspective in Multi-Tenant mode."""
        col = db.session.get(College, college_id)
        if col:
            session['college_id'] = col.id
            session['college_name'] = col.name
            session['college_code'] = col.code
            flash(f"Switched active campus to {col.name}.", 'info')
        return redirect(request.referrer or url_for('dashboard'))

    @app.route('/register-college', methods=['GET', 'POST'])
    def register_college():
        """Allows any college or university to onboard onto the platform."""
        if request.method == 'POST':
            name = request.form.get('college_name', '').strip()
            code = request.form.get('campus_code', '').strip().lower()
            city = request.form.get('city', 'Bengaluru').strip()
            state = request.form.get('state', 'Karnataka').strip()
            canteen_name = request.form.get('canteen_name', 'Campus Dining Hall').strip()
            admin_name = request.form.get('admin_name', 'Canteen Admin').strip()
            admin_email = request.form.get('admin_email', '').strip()
            admin_password = request.form.get('admin_password', '').strip()

            if not name or not code or not admin_email or not admin_password:
                flash('Please fill out all required fields.', 'danger')
                return render_template('register_college.html')

            existing_col = College.query.filter_by(code=code).first()
            if existing_col:
                flash(f"Campus code '{code}' is already registered. Please choose another code.", 'warning')
                return render_template('register_college.html')

            existing_user = User.query.filter_by(email=admin_email).first()
            if existing_user:
                flash(f"An account with email '{admin_email}' already exists. Please sign in or use another email.", 'warning')
                return render_template('register_college.html')

            col = College(
                name=name,
                code=code,
                city=city,
                state=state,
                canteen_name=canteen_name,
                contact_email=admin_email
            )
            db.session.add(col)
            db.session.flush()

            user = User(
                college_id=col.id,
                username=f"admin_{code}",
                email=admin_email,
                full_name=admin_name,
                role='admin'
            )
            user.set_password(admin_password)
            db.session.add(user)
            db.session.flush()

            # Seed basic categories and sample dishes for this college
            starter_dishes = [
                ('Steamed White Rice', 1, 45.0, 180.0),
                ('Wheat Chapati / Roti', 2, 60.0, 120.0),
                ('Dal Tadka / Fry', 3, 70.0, 150.0),
                ('Samosa with Chutney', 4, 95.0, 120.0),
                ('Masala Tea', 5, 40.0, 120.0)
            ]
            for d_name, cat_id, cost, portion in starter_dishes:
                item = FoodItem(
                    college_id=col.id,
                    category_id=cat_id,
                    name=d_name,
                    avg_cost_per_kg=cost,
                    standard_portion_grams=portion,
                    is_active=True
                )
                db.session.add(item)

            db.session.commit()

            session['user_id'] = user.id
            session['role'] = user.role
            session['username'] = user.username
            session['full_name'] = user.full_name
            session['college_id'] = col.id
            session['college_name'] = col.name
            session['college_code'] = col.code

            flash(f"Welcome to WasteZero! {col.name} has been successfully onboarded.", 'success')
            return redirect(url_for('dashboard'))

        return render_template('register_college.html')

    @app.route('/leaderboard')
    def leaderboard():
        """Inter-College Zero-Waste Sustainability Leaderboard."""
        board = AnalyticsEngine.get_intercollege_leaderboard()
        return render_template('leaderboard.html', leaderboard=board)

    # ==========================================
    # Dashboard Routes
    # ==========================================
    @app.route('/')
    @app.route('/dashboard')
    def dashboard():
        # Auto-login as Admin if no active session for convenient exploration
        if 'user_id' not in session:
            admin_user = User.query.filter_by(role='admin').first()
            if admin_user:
                session['user_id'] = admin_user.id
                session['role'] = admin_user.role
                session['username'] = admin_user.username
                session['full_name'] = admin_user.full_name
            else:
                session['role'] = 'admin'
                session['full_name'] = 'Administrator'

        # Filter parameters
        filter_period = request.args.get('period', '30')  # 7, 30, 90, all
        start_date = None
        end_date = date.today()

        if filter_period == '7':
            start_date = end_date - timedelta(days=7)
        elif filter_period == '30':
            start_date = end_date - timedelta(days=30)
        elif filter_period == '90':
            start_date = end_date - timedelta(days=90)
        elif filter_period == 'custom':
            s_str = request.args.get('start_date')
            e_str = request.args.get('end_date')
            if s_str:
                start_date = datetime.strptime(s_str, '%Y-%m-%d').date()
            if e_str:
                end_date = datetime.strptime(e_str, '%Y-%m-%d').date()

        # Compute KPI summary
        college_id = session.get('college_id')
        kpis = AnalyticsEngine.get_summary_kpis(start_date, end_date, college_id=college_id)

        # Timeline chart data
        time_series = AnalyticsEngine.get_time_series_data(days=30 if filter_period not in ['7', '90'] else int(filter_period))

        # Category breakdown
        category_data = AnalyticsEngine.get_category_breakdown(start_date, end_date)

        # Session breakdown
        session_data = AnalyticsEngine.get_meal_session_analysis(start_date, end_date)

        # Top wasted food items
        top_items = AnalyticsEngine.get_top_wasted_items(limit=8, start_date=start_date, end_date=end_date)

        # Day of week patterns
        dow_data = AnalyticsEngine.get_day_of_week_patterns()

        # Recent logs
        recent_query = WasteLog.query
        if college_id:
            recent_query = recent_query.filter((WasteLog.college_id == college_id) | (WasteLog.college_id.is_(None)))
        recent_logs = recent_query.order_by(WasteLog.log_date.desc(), WasteLog.id.desc()).limit(10).all()

        # Active recommendations count
        recs_count = SmartRecommendation.query.filter_by(is_active=True).count()

        return render_template(
            'dashboard.html',
            kpis=kpis,
            time_series=time_series,
            category_data=category_data,
            session_data=session_data,
            top_items=top_items,
            dow_data=dow_data,
            recent_logs=recent_logs,
            recs_count=recs_count,
            filter_period=filter_period,
            start_date=start_date.strftime('%Y-%m-%d') if start_date else '',
            end_date=end_date.strftime('%Y-%m-%d') if end_date else ''
        )

    # ==========================================
    # Waste Recording Routes (Canteen Staff)
    # ==========================================
    @app.route('/record', methods=['GET', 'POST'])
    def record_waste():
        if request.method == 'POST':
            try:
                log_date_str = request.form.get('log_date', date.today().strftime('%Y-%m-%d'))
                log_date = datetime.strptime(log_date_str, '%Y-%m-%d').date()
                meal_session = request.form.get('meal_session', 'Lunch')
                food_item_id = int(request.form.get('food_item_id'))
                unit = request.form.get('unit', 'kg')  # 'kg' or 'g'

                # Raw inputs
                prep_raw = float(request.form.get('prepared_qty', 0))
                serv_raw = float(request.form.get('served_qty', 0))
                plate_waste_raw = float(request.form.get('plate_waste_qty', 0))
                waste_raw = request.form.get('wasted_qty', '').strip()

                # Conversion factor if entered in grams
                multiplier = 0.001 if unit == 'g' else 1.0

                prepared_kg = round(prep_raw * multiplier, 2)
                served_kg = round(serv_raw * multiplier, 2)
                plate_waste_kg = round(plate_waste_raw * multiplier, 2)

                # Validation: Prepared cannot be 0
                if prepared_kg <= 0:
                    flash('Prepared quantity must be greater than zero.', 'danger')
                    return redirect(url_for('record_waste'))

                # Calculate or validate wasted quantity
                if waste_raw:
                    wasted_kg = round(float(waste_raw) * multiplier, 2)
                else:
                    # Auto-compute: unserved kitchen surplus + plate waste
                    surplus_kg = max(0.0, prepared_kg - served_kg)
                    wasted_kg = round(surplus_kg + plate_waste_kg, 2)

                if wasted_kg > prepared_kg:
                    flash('Wasted quantity cannot exceed prepared quantity.', 'danger')
                    return redirect(url_for('record_waste'))

                consumed_kg = max(0.0, round(prepared_kg - wasted_kg, 2))
                production_waste_kg = max(0.0, round(wasted_kg - plate_waste_kg, 2))
                waste_pct = round((wasted_kg / prepared_kg * 100), 1)

                food_item = db.session.get(FoodItem, food_item_id)
                cost_loss = round(wasted_kg * food_item.avg_cost_per_kg, 2) if food_item else 0.0
                co2_loss = round(wasted_kg * Config.AVG_CO2E_PER_KG_FOOD, 2)

                attendance = int(request.form.get('attendance', 300) or 300)
                waste_reason = request.form.get('waste_reason', 'Normal Fluctuation')
                notes = request.form.get('notes', '').strip()

                user_id = session.get('user_id')
                college_id = session.get('college_id')

                log = WasteLog(
                    college_id=college_id,
                    log_date=log_date,
                    meal_session=meal_session,
                    food_item_id=food_item_id,
                    prepared_kg=prepared_kg,
                    served_kg=served_kg,
                    consumed_kg=consumed_kg,
                    wasted_kg=wasted_kg,
                    production_waste_kg=production_waste_kg,
                    plate_waste_kg=plate_waste_kg,
                    waste_percentage=waste_pct,
                    cost_loss=cost_loss,
                    co2_loss=co2_loss,
                    attendance=attendance,
                    waste_reason=waste_reason,
                    notes=notes,
                    recorded_by_id=user_id
                )
                db.session.add(log)
                db.session.commit()

                flash(
                    f"Successfully logged {food_item.name}: {wasted_kg} kg wasted ({waste_pct}%).",
                    'success'
                )
                return redirect(url_for('record_waste'))

            except Exception as e:
                db.session.rollback()
                flash(f"Error saving food waste record: {str(e)}", 'danger')
                return redirect(url_for('record_waste'))

        # GET: Fetch categories and food items
        categories = FoodCategory.query.order_by(FoodCategory.name).all()
        food_items = FoodItem.query.filter_by(is_active=True).order_by(FoodItem.name).all()

        # Today's and recent logged items (filtered by active college)
        college_id = session.get('college_id')
        today_q = WasteLog.query.filter_by(log_date=date.today())
        recent_q = WasteLog.query
        if college_id:
            today_q = today_q.filter((WasteLog.college_id == college_id) | (WasteLog.college_id.is_(None)))
            recent_q = recent_q.filter((WasteLog.college_id == college_id) | (WasteLog.college_id.is_(None)))
        today_logs = today_q.order_by(WasteLog.id.desc()).all()
        recent_logs = recent_q.order_by(WasteLog.log_date.desc(), WasteLog.id.desc()).limit(20).all()

        return render_template(
            'record_waste.html',
            categories=categories,
            food_items=food_items,
            today_logs=today_logs,
            recent_logs=recent_logs,
            active_session=get_current_session()
        )

    @app.route('/record/delete/<int:log_id>', methods=['POST'])
    def delete_record(log_id):
        log = db.session.get(WasteLog, log_id)
        if not log:
            flash('Record not found.', 'danger')
            return redirect(request.referrer or url_for('record_waste'))
        db.session.delete(log)
        db.session.commit()
        flash('Record deleted successfully.', 'success')
        return redirect(request.referrer or url_for('record_waste'))

    # ==========================================
    # Pattern Analysis & Deep Insights Routes
    # ==========================================
    @app.route('/analytics')
    def analytics():
        patterns = AnalyticsEngine.identify_recurring_patterns()
        top_wasted = AnalyticsEngine.get_top_wasted_items(limit=12)
        dow_patterns = AnalyticsEngine.get_day_of_week_patterns()
        session_patterns = AnalyticsEngine.get_meal_session_analysis()
        category_patterns = AnalyticsEngine.get_category_breakdown()

        # Root cause distribution (Plate vs Kitchen Production surplus)
        kpis = AnalyticsEngine.get_summary_kpis()
        plate_kg = kpis['plate_waste_kg']
        prod_kg = kpis['production_waste_kg']
        total_kg = kpis['total_wasted_kg']

        plate_pct = round((plate_kg / total_kg * 100), 1) if total_kg > 0 else 0
        prod_pct = round((prod_kg / total_kg * 100), 1) if total_kg > 0 else 0

        return render_template(
            'analytics.html',
            patterns=patterns,
            top_wasted=top_wasted,
            dow_patterns=dow_patterns,
            session_patterns=session_patterns,
            category_patterns=category_patterns,
            plate_kg=plate_kg,
            prod_kg=prod_kg,
            plate_pct=plate_pct,
            prod_pct=prod_pct,
            kpis=kpis
        )

    # ==========================================
    # Machine Learning Predictions & Planning
    # ==========================================
    @app.route('/predictions', methods=['GET', 'POST'])
    def predictions():
        food_items = FoodItem.query.filter_by(is_active=True).order_by(FoodItem.name).all()
        categories = FoodCategory.query.order_by(FoodCategory.name).all()
        metrics = MLEngine.get_metrics()

        prediction_result = None
        target_date_str = (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
        selected_session = 'Lunch'
        selected_item_id = food_items[0].id if food_items else None
        selected_attendance = 350
        selected_buffer = 6.0

        if request.method == 'POST':
            target_date_str = request.form.get('target_date', target_date_str)
            selected_session = request.form.get('meal_session', 'Lunch')
            selected_item_id = int(request.form.get('food_item_id'))
            selected_attendance = int(request.form.get('attendance', 350))
            selected_buffer = float(request.form.get('buffer_pct', 6.0))

            prediction_result = MLEngine.predict_requirement(
                food_item_id=selected_item_id,
                meal_session=selected_session,
                target_date_str=target_date_str,
                attendance=selected_attendance,
                safety_buffer=(selected_buffer / 100.0)
            )

            # Option to save prediction record
            if request.form.get('save_plan') == 'true' and 'error' not in prediction_result:
                target_dt = datetime.strptime(target_date_str, '%Y-%m-%d').date()
                rec = PredictionRecord(
                    target_date=target_dt,
                    meal_session=selected_session,
                    food_item_id=selected_item_id,
                    predicted_consumption_kg=prediction_result['predicted_consumption_kg'],
                    recommended_prep_kg=prediction_result['recommended_prep_kg'],
                    buffer_percentage=selected_buffer,
                    risk_level=prediction_result['risk_level'],
                    estimated_savings_kg=prediction_result['potential_saving_kg'],
                    notes=prediction_result['risk_reason']
                )
                db.session.add(rec)
                db.session.commit()
                flash('Preparation requirement saved to production plan.', 'success')

        # Recent saved prediction plans
        saved_plans = PredictionRecord.query.order_by(PredictionRecord.target_date.desc(), PredictionRecord.id.desc()).limit(10).all()

        return render_template(
            'predictions.html',
            food_items=food_items,
            categories=categories,
            metrics=metrics,
            result=prediction_result,
            target_date=target_date_str,
            selected_session=selected_session,
            selected_item_id=selected_item_id,
            selected_attendance=selected_attendance,
            selected_buffer=selected_buffer,
            saved_plans=saved_plans
        )

    @app.route('/predictions/retrain', methods=['POST'])
    def retrain_model():
        res = MLEngine.train_models()
        if res.get('status') == 'success':
            flash(f"ML Model retrained successfully on {res['metrics']['samples_trained']} historical records! R² Score: {res['metrics']['r2_score']}", 'success')
        else:
            flash(f"Could not retrain: {res.get('status')}", 'warning')
        return redirect(url_for('predictions'))

    # ==========================================
    # Smart Recommendations & Insights
    # ==========================================
    @app.route('/recommendations')
    def recommendations():
        recs = SmartRecommendation.query.order_by(SmartRecommendation.created_at.desc()).all()
        patterns = AnalyticsEngine.identify_recurring_patterns()

        # Potential aggregate savings
        total_saving_kg = sum(r.potential_saving_kg for r in recs if r.is_active)
        total_saving_cost = sum(r.potential_saving_cost for r in recs if r.is_active)

        return render_template(
            'recommendations.html',
            recommendations=recs,
            patterns=patterns,
            total_saving_kg=round(total_saving_kg, 1),
            total_saving_cost=round(total_saving_cost, 2)
        )

    @app.route('/recommendations/toggle/<int:rec_id>', methods=['POST'])
    def toggle_recommendation(rec_id):
        rec = db.session.get(SmartRecommendation, rec_id)
        if not rec:
            flash('Recommendation not found.', 'danger')
            return redirect(url_for('recommendations'))
        rec.is_active = not rec.is_active
        db.session.commit()
        status = 'active' if rec.is_active else 'archived'
        flash(f'Recommendation marked as {status}.', 'info')
        return redirect(url_for('recommendations'))

    # ==========================================
    # Reports & Sustainability Scorecard
    # ==========================================
    @app.route('/reports')
    def reports():
        kpis_30d = AnalyticsEngine.get_summary_kpis(
            start_date=date.today() - timedelta(days=30),
            end_date=date.today()
        )
        category_breakdown = AnalyticsEngine.get_category_breakdown(
            start_date=date.today() - timedelta(days=30),
            end_date=date.today()
        )
        session_breakdown = AnalyticsEngine.get_meal_session_analysis(
            start_date=date.today() - timedelta(days=30),
            end_date=date.today()
        )
        top_items = AnalyticsEngine.get_top_wasted_items(limit=10)

        # Sustainability Grade Calculation
        waste_pct = kpis_30d['waste_percentage']
        if waste_pct < 8.0:
            sustainability_grade = 'A+'
            grade_color = 'success'
            grade_desc = 'World-class food waste efficiency. Exceeds standard ESG benchmarks.'
        elif waste_pct < 12.0:
            sustainability_grade = 'A'
            grade_color = 'success'
            grade_desc = 'High efficiency. Minor opportunities in high-turnout sessions.'
        elif waste_pct < 16.0:
            sustainability_grade = 'B'
            grade_color = 'primary'
            grade_desc = 'Acceptable baseline, but above ideal institutional standards.'
        elif waste_pct < 22.0:
            sustainability_grade = 'C'
            grade_color = 'warning'
            grade_desc = 'Moderate waste level. Kitchen over-preparation observed.'
        else:
            sustainability_grade = 'D'
            grade_color = 'danger'
            grade_desc = 'Critical waste level. Urgent portion resizing and batch cooking required.'

        water_saved_liters = round(kpis_30d['total_wasted_kg'] * Config.AVG_WATER_LITERS_PER_KG, 0)

        return render_template(
            'reports.html',
            kpis=kpis_30d,
            categories=category_breakdown,
            sessions=session_breakdown,
            top_items=top_items,
            grade=sustainability_grade,
            grade_color=grade_color,
            grade_desc=grade_desc,
            water_liters=water_saved_liters
        )

    @app.route('/export/waste-logs.csv')
    def export_csv():
        logs = WasteLog.query.order_by(WasteLog.log_date.desc()).all()
        si = io.StringIO()
        writer = csv.writer(si)

        writer.writerow([
            'Log ID', 'Date', 'Meal Session', 'Food Item', 'Category',
            'Prepared (kg)', 'Served (kg)', 'Consumed (kg)', 'Wasted (kg)',
            'Kitchen Surplus (kg)', 'Plate Waste (kg)', 'Waste %',
            'Cost Loss (INR)', 'CO2 Emission (kg)', 'Attendance', 'Waste Reason', 'Notes'
        ])

        for l in logs:
            writer.writerow([
                l.id,
                l.log_date.strftime('%Y-%m-%d'),
                l.meal_session,
                l.food_item.name if l.food_item else '',
                l.food_item.category.name if l.food_item and l.food_item.category else '',
                l.prepared_kg,
                l.served_kg,
                l.consumed_kg,
                l.wasted_kg,
                l.production_waste_kg,
                l.plate_waste_kg,
                l.waste_percentage,
                l.cost_loss,
                l.co2_loss,
                l.attendance,
                l.waste_reason,
                l.notes or ''
            ])

        output = make_response(si.getvalue())
        output.headers["Content-Disposition"] = "attachment; filename=canteen_food_waste_report.csv"
        output.headers["Content-Type"] = "text/csv; charset=utf-8"
        return output

    # ==========================================
    # Canteen Menu & Dishes Management (CRUD)
    # ==========================================
    @app.route('/menu')
    def menu_management():
        college_id = session.get('college_id')
        categories = FoodCategory.query.order_by(FoodCategory.name).all()
        q = FoodItem.query
        if college_id:
            q = q.filter((FoodItem.college_id == college_id) | (FoodItem.college_id.is_(None)))
        food_items = q.order_by(FoodItem.category_id, FoodItem.name).all()
        return render_template('menu.html', categories=categories, food_items=food_items)

    @app.route('/menu/item/add', methods=['POST'])
    def add_food_item():
        try:
            college_id = session.get('college_id')
            name = request.form.get('name', '').strip()
            category_id = int(request.form.get('category_id'))
            cost = float(request.form.get('avg_cost_per_kg', 80.0))
            portion = float(request.form.get('standard_portion_grams', 150.0))

            if not name:
                flash('Item name is required.', 'danger')
                return redirect(url_for('menu_management'))

            item = FoodItem(
                college_id=college_id,
                category_id=category_id,
                name=name,
                avg_cost_per_kg=cost,
                standard_portion_grams=portion,
                is_active=True
            )
            db.session.add(item)
            db.session.commit()
            flash(f"Dish '{name}' added to active canteen menu.", 'success')
        except Exception as e:
            db.session.rollback()
            flash(f"Error adding dish: {str(e)}", 'danger')
        return redirect(url_for('menu_management'))

    @app.route('/menu/item/edit/<int:item_id>', methods=['POST'])
    def edit_food_item(item_id):
        item = db.session.get(FoodItem, item_id)
        if not item:
            flash('Item not found.', 'danger')
            return redirect(url_for('menu_management'))
        try:
            item.name = request.form.get('name', item.name).strip()
            item.category_id = int(request.form.get('category_id', item.category_id))
            item.avg_cost_per_kg = float(request.form.get('avg_cost_per_kg', item.avg_cost_per_kg))
            item.standard_portion_grams = float(request.form.get('standard_portion_grams', item.standard_portion_grams))
            item.is_active = request.form.get('is_active') == 'true'
            db.session.commit()
            flash(f"Dish '{item.name}' updated successfully.", 'success')
        except Exception as e:
            db.session.rollback()
            flash(f"Error updating dish: {str(e)}", 'danger')
        return redirect(url_for('menu_management'))

    @app.route('/menu/item/delete/<int:item_id>', methods=['POST'])
    def delete_food_item(item_id):
        item = db.session.get(FoodItem, item_id)
        if item:
            # Check if logs exist
            if item.waste_logs:
                # Soft delete
                item.is_active = False
                db.session.commit()
                flash(f"Dish '{item.name}' deactivated (historical logs preserved).", 'info')
            else:
                db.session.delete(item)
                db.session.commit()
                flash(f"Dish '{item.name}' deleted.", 'success')
        return redirect(url_for('menu_management'))

    @app.route('/menu/category/add', methods=['POST'])
    def add_category():
        try:
            name = request.form.get('name', '').strip()
            desc = request.form.get('description', '').strip()
            icon = request.form.get('icon', 'utensils').strip()
            if not name:
                flash('Category name is required.', 'danger')
                return redirect(url_for('menu_management'))
            cat = FoodCategory(name=name, description=desc, icon=icon)
            db.session.add(cat)
            db.session.commit()
            flash(f"Category '{name}' created.", 'success')
        except Exception as e:
            db.session.rollback()
            flash(f"Error creating category: {str(e)}", 'danger')
        return redirect(url_for('menu_management'))

    @app.route('/api/food-items/quick-add', methods=['POST'])
    def api_quick_add_item():
        """Allows canteen staff to register a daily special dish on the fly directly from the recording screen."""
        data = request.get_json() or {}
        name = data.get('name', '').strip()
        category_id = int(data.get('category_id', 1))
        cost = float(data.get('avg_cost_per_kg', 80.0))
        portion = float(data.get('standard_portion_grams', 150.0))

        if not name:
            return jsonify({'status': 'error', 'message': 'Dish name required'}), 400

        item = FoodItem(
            name=name,
            category_id=category_id,
            avg_cost_per_kg=cost,
            standard_portion_grams=portion,
            is_active=True
        )
        db.session.add(item)
        db.session.commit()
        return jsonify({'status': 'success', 'item': item.to_dict()})

    # ==========================================
    # Real-Time Operational Settings & Data Purge
    # ==========================================
    @app.route('/settings')
    def settings_view():
        total_logs = WasteLog.query.count()
        total_items = FoodItem.query.count()
        total_cats = FoodCategory.query.count()
        total_plans = PredictionRecord.query.count()
        ml_metrics = MLEngine.get_metrics()
        db_mode = 'MySQL' if Config.USE_MYSQL else 'SQLite'

        return render_template(
            'settings.html',
            total_logs=total_logs,
            total_items=total_items,
            total_cats=total_cats,
            total_plans=total_plans,
            ml_metrics=ml_metrics,
            db_mode=db_mode
        )

    @app.route('/settings/clear-test-data', methods=['POST'])
    def clear_test_data():
        """Purges test/dummy waste records and prediction plans to start with a 100% clean live operational database."""
        try:
            num_deleted = db.session.query(WasteLog).delete()
            db.session.query(PredictionRecord).delete()
            db.session.commit()
            flash(f"Clean slate initialized! Purged {num_deleted} test records. Ready for real-time live canteen logging.", 'success')
        except Exception as e:
            db.session.rollback()
            flash(f"Error purging test records: {str(e)}", 'danger')
        return redirect(url_for('settings_view'))

    @app.route('/settings/seed-demo-data', methods=['POST'])
    def seed_demo_data():
        """Restores realistic demo sample data if desired for demonstrations."""
        from seed_data import seed_database
        try:
            seed_database()
            flash('Demo sample dataset loaded successfully!', 'success')
        except Exception as e:
            flash(f"Error loading demo dataset: {str(e)}", 'danger')
        return redirect(url_for('settings_view'))

    # ==========================================
    # Dynamic JSON API Endpoints
    # ==========================================
    @app.route('/api/food-items/<int:category_id>')
    def api_food_items(category_id):
        items = FoodItem.query.filter_by(category_id=category_id, is_active=True).all()
        return jsonify([it.to_dict() for it in items])

    @app.route('/api/predict', methods=['POST'])
    def api_predict():
        data = request.get_json() or {}
        item_id = data.get('food_item_id')
        session_name = data.get('meal_session', 'Lunch')
        target_date = data.get('target_date', date.today().strftime('%Y-%m-%d'))
        attendance = int(data.get('attendance', 350))
        buffer_pct = float(data.get('buffer_percentage', 6.0))

        result = MLEngine.predict_requirement(
            food_item_id=item_id,
            meal_session=session_name,
            target_date_str=target_date,
            attendance=attendance,
            safety_buffer=(buffer_pct / 100.0)
        )
        return jsonify(result)

    @app.route('/api/seed-database', methods=['POST'])
    def api_seed_database():
        from seed_data import seed_database
        try:
            seed_database()
            return jsonify({'status': 'success', 'message': 'Database seeded successfully!'})
        except Exception as e:
            return jsonify({'status': 'error', 'message': str(e)}), 500

    return app

if __name__ == '__main__':
    app = create_app()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
