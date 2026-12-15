from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class College(db.Model):
    __tablename__ = 'colleges'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)            # e.g. "BMS Institute of Technology"
    code = db.Column(db.String(30), unique=True, nullable=False) # e.g. "bmsit"
    city = db.Column(db.String(80), default='Bengaluru')
    state = db.Column(db.String(80), default='Karnataka')
    canteen_name = db.Column(db.String(100), default='Main Campus Canteen')
    contact_email = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.now)

    users = db.relationship('User', backref='college', lazy=True)
    food_items = db.relationship('FoodItem', backref='college', lazy=True)
    waste_logs = db.relationship('WasteLog', backref='college', lazy=True)
    prediction_records = db.relationship('PredictionRecord', backref='college', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'code': self.code,
            'city': self.city,
            'state': self.state,
            'canteen_name': self.canteen_name,
            'contact_email': self.contact_email
        }


class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('colleges.id'), nullable=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='staff')  # 'admin', 'staff', 'management'
    full_name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'college_id': self.college_id,
            'college_name': self.college.name if self.college else 'General Campus',
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'full_name': self.full_name
        }


class FoodCategory(db.Model):
    __tablename__ = 'food_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(255))
    icon = db.Column(db.String(50), default='utensils')
    items = db.relationship('FoodItem', backref='category', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'icon': self.icon
        }


class FoodItem(db.Model):
    __tablename__ = 'food_items'
    
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('colleges.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('food_categories.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    avg_cost_per_kg = db.Column(db.Float, default=80.0)  # in INR ₹
    standard_portion_grams = db.Column(db.Float, default=150.0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    waste_logs = db.relationship('WasteLog', backref='food_item', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else '',
            'name': self.name,
            'avg_cost_per_kg': self.avg_cost_per_kg,
            'standard_portion_grams': self.standard_portion_grams,
            'is_active': self.is_active
        }


class WasteLog(db.Model):
    __tablename__ = 'waste_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('colleges.id'), nullable=True)
    log_date = db.Column(db.Date, nullable=False, default=date.today)
    meal_session = db.Column(db.String(20), nullable=False)  # 'Breakfast', 'Lunch', 'Snacks', 'Dinner'
    food_item_id = db.Column(db.Integer, db.ForeignKey('food_items.id'), nullable=False)
    
    # Quantities in Kilograms (KG)
    prepared_kg = db.Column(db.Float, nullable=False)
    served_kg = db.Column(db.Float, nullable=False)
    consumed_kg = db.Column(db.Float, nullable=False)
    wasted_kg = db.Column(db.Float, nullable=False)
    
    # Granular Breakdown (Kitchen surplus vs Plate waste)
    production_waste_kg = db.Column(db.Float, default=0.0)  # Leftover unserved
    plate_waste_kg = db.Column(db.Float, default=0.0)       # Leftover on plates
    
    waste_percentage = db.Column(db.Float, nullable=False)  # (wasted_kg / prepared_kg) * 100
    cost_loss = db.Column(db.Float, default=0.0)            # wasted_kg * avg_cost_per_kg
    co2_loss = db.Column(db.Float, default=0.0)             # wasted_kg * 2.5 kg CO2e
    
    attendance = db.Column(db.Integer, default=300)
    waste_reason = db.Column(db.String(100), default='Normal Fluctuation')
    notes = db.Column(db.Text)
    
    recorded_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    recorder = db.relationship('User', backref='recorded_logs', foreign_keys=[recorded_by_id])
    
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'log_date': self.log_date.strftime('%Y-%m-%d') if self.log_date else '',
            'meal_session': self.meal_session,
            'food_item_id': self.food_item_id,
            'food_item_name': self.food_item.name if self.food_item else '',
            'category_name': self.food_item.category.name if self.food_item and self.food_item.category else '',
            'prepared_kg': round(self.prepared_kg, 2),
            'served_kg': round(self.served_kg, 2),
            'consumed_kg': round(self.consumed_kg, 2),
            'wasted_kg': round(self.wasted_kg, 2),
            'production_waste_kg': round(self.production_waste_kg, 2),
            'plate_waste_kg': round(self.plate_waste_kg, 2),
            'waste_percentage': round(self.waste_percentage, 1),
            'cost_loss': round(self.cost_loss, 2),
            'co2_loss': round(self.co2_loss, 2),
            'attendance': self.attendance,
            'waste_reason': self.waste_reason,
            'notes': self.notes or '',
            'recorded_by': self.recorder.full_name if self.recorder else 'Staff'
        }


class PredictionRecord(db.Model):
    __tablename__ = 'prediction_records'
    
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('colleges.id'), nullable=True)
    target_date = db.Column(db.Date, nullable=False)
    meal_session = db.Column(db.String(20), nullable=False)
    food_item_id = db.Column(db.Integer, db.ForeignKey('food_items.id'), nullable=False)
    food_item = db.relationship('FoodItem')
    
    predicted_consumption_kg = db.Column(db.Float, nullable=False)
    recommended_prep_kg = db.Column(db.Float, nullable=False)
    buffer_percentage = db.Column(db.Float, default=6.0)
    risk_level = db.Column(db.String(20), default='Low')  # 'Low', 'Medium', 'High'
    estimated_savings_kg = db.Column(db.Float, default=0.0)
    notes = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'target_date': self.target_date.strftime('%Y-%m-%d'),
            'meal_session': self.meal_session,
            'food_item_name': self.food_item.name if self.food_item else '',
            'predicted_consumption_kg': round(self.predicted_consumption_kg, 2),
            'recommended_prep_kg': round(self.recommended_prep_kg, 2),
            'risk_level': self.risk_level,
            'estimated_savings_kg': round(self.estimated_savings_kg, 2)
        }


class SmartRecommendation(db.Model):
    __tablename__ = 'smart_recommendations'
    
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('colleges.id'), nullable=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), default='Kitchen Preparation')  # 'Portion Control', 'Preparation Adjustment', 'Menu Scheduling', 'Storage'
    severity = db.Column(db.String(20), default='warning')  # 'info', 'warning', 'danger', 'success'
    potential_saving_kg = db.Column(db.Float, default=0.0)
    potential_saving_cost = db.Column(db.Float, default=0.0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'message': self.message,
            'category': self.category,
            'severity': self.severity,
            'potential_saving_kg': round(self.potential_saving_kg, 1),
            'potential_saving_cost': round(self.potential_saving_cost, 2),
            'is_active': self.is_active,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M')
        }
