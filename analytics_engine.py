import pandas as pd
import numpy as np
from datetime import datetime, date, timedelta
from sqlalchemy import func
from models import db, WasteLog, FoodItem, FoodCategory, SmartRecommendation

class AnalyticsEngine:
    @staticmethod
    def get_summary_kpis(start_date=None, end_date=None, college_id=None):
        """
        Calculate overall summary KPIs for the dashboard.
        """
        query = db.session.query(
            func.coalesce(func.sum(WasteLog.prepared_kg), 0).label('total_prepared'),
            func.coalesce(func.sum(WasteLog.consumed_kg), 0).label('total_consumed'),
            func.coalesce(func.sum(WasteLog.wasted_kg), 0).label('total_wasted'),
            func.coalesce(func.sum(WasteLog.plate_waste_kg), 0).label('total_plate_waste'),
            func.coalesce(func.sum(WasteLog.production_waste_kg), 0).label('total_prod_waste'),
            func.coalesce(func.sum(WasteLog.cost_loss), 0).label('total_cost_loss'),
            func.coalesce(func.sum(WasteLog.co2_loss), 0).label('total_co2_loss'),
            func.count(WasteLog.id).label('total_logs')
        )
        
        if college_id:
            query = query.filter((WasteLog.college_id == college_id) | (WasteLog.college_id.is_(None)))
        if start_date:
            query = query.filter(WasteLog.log_date >= start_date)
        if end_date:
            query = query.filter(WasteLog.log_date <= end_date)
            
        row = query.first()
        
        total_prepared = float(row.total_prepared)
        total_consumed = float(row.total_consumed)
        total_wasted = float(row.total_wasted)
        
        waste_pct = (total_wasted / total_prepared * 100) if total_prepared > 0 else 0.0
        
        # Calculate comparison with prior period of same duration
        prev_pct_change = 0.0
        if start_date and end_date:
            duration = (end_date - start_date).days + 1
            prev_start = start_date - timedelta(days=duration)
            prev_end = start_date - timedelta(days=1)
            
            prev_row = db.session.query(
                func.coalesce(func.sum(WasteLog.prepared_kg), 0).label('prep'),
                func.coalesce(func.sum(WasteLog.wasted_kg), 0).label('waste')
            ).filter(WasteLog.log_date >= prev_start, WasteLog.log_date <= prev_end).first()
            
            if prev_row and prev_row.prep > 0:
                prev_waste_pct = (prev_row.waste / prev_row.prep) * 100
                prev_pct_change = round(waste_pct - prev_waste_pct, 1)

        return {
            'total_prepared_kg': round(total_prepared, 1),
            'total_consumed_kg': round(total_consumed, 1),
            'total_wasted_kg': round(total_wasted, 1),
            'waste_percentage': round(waste_pct, 1),
            'plate_waste_kg': round(float(row.total_plate_waste), 1),
            'production_waste_kg': round(float(row.total_prod_waste), 1),
            'total_cost_loss': round(float(row.total_cost_loss), 2),
            'total_co2_loss': round(float(row.total_co2_loss), 1),
            'total_logs': int(row.total_logs),
            'trend_change': prev_pct_change
        }

    @staticmethod
    def get_time_series_data(days=30):
        """
        Return daily timeline of Prepared, Consumed, and Wasted food.
        """
        cutoff_date = date.today() - timedelta(days=days)
        
        logs = db.session.query(
            WasteLog.log_date,
            func.sum(WasteLog.prepared_kg).label('prepared'),
            func.sum(WasteLog.consumed_kg).label('consumed'),
            func.sum(WasteLog.wasted_kg).label('wasted')
        ).filter(WasteLog.log_date >= cutoff_date)\
         .group_by(WasteLog.log_date)\
         .order_by(WasteLog.log_date.asc())\
         .all()
         
        dates = []
        prepared = []
        consumed = []
        wasted = []
        waste_pcts = []
        
        for r in logs:
            d_str = r.log_date.strftime('%Y-%m-%d')
            dates.append(d_str)
            p = round(float(r.prepared), 1)
            c = round(float(r.consumed), 1)
            w = round(float(r.wasted), 1)
            prepared.append(p)
            consumed.append(c)
            wasted.append(w)
            waste_pcts.append(round((w / p * 100), 1) if p > 0 else 0)
            
        return {
            'labels': dates,
            'prepared': prepared,
            'consumed': consumed,
            'wasted': wasted,
            'waste_pcts': waste_pcts
        }

    @staticmethod
    def get_category_breakdown(start_date=None, end_date=None):
        """
        Waste quantity and cost broken down by category.
        """
        query = db.session.query(
            FoodCategory.name,
            func.sum(WasteLog.wasted_kg).label('wasted'),
            func.sum(WasteLog.prepared_kg).label('prepared'),
            func.sum(WasteLog.cost_loss).label('cost')
        ).join(FoodItem, FoodItem.id == WasteLog.food_item_id)\
         .join(FoodCategory, FoodCategory.id == FoodItem.category_id)
         
        if start_date:
            query = query.filter(WasteLog.log_date >= start_date)
        if end_date:
            query = query.filter(WasteLog.log_date <= end_date)
            
        rows = query.group_by(FoodCategory.name).order_by(func.sum(WasteLog.wasted_kg).desc()).all()
        
        labels = [r[0] for r in rows]
        wasted_vals = [round(float(r[1]), 1) for r in rows]
        prepared_vals = [round(float(r[2]), 1) for r in rows]
        costs = [round(float(r[3]), 2) for r in rows]
        percentages = [
            round((w / p * 100), 1) if p > 0 else 0
            for w, p in zip(wasted_vals, prepared_vals)
        ]
        
        return {
            'labels': labels,
            'wasted': wasted_vals,
            'prepared': prepared_vals,
            'costs': costs,
            'percentages': percentages
        }

    @staticmethod
    def get_meal_session_analysis(start_date=None, end_date=None):
        """
        Breakdown of food prepared, consumed, and wasted across meal sessions.
        """
        query = db.session.query(
            WasteLog.meal_session,
            func.sum(WasteLog.prepared_kg).label('prepared'),
            func.sum(WasteLog.consumed_kg).label('consumed'),
            func.sum(WasteLog.wasted_kg).label('wasted'),
            func.sum(WasteLog.cost_loss).label('cost')
        )
        if start_date:
            query = query.filter(WasteLog.log_date >= start_date)
        if end_date:
            query = query.filter(WasteLog.log_date <= end_date)
            
        rows = query.group_by(WasteLog.meal_session).all()
        
        # Standardize order: Breakfast, Lunch, Snacks, Dinner
        session_order = ['Breakfast', 'Lunch', 'Snacks', 'Dinner']
        data_map = {
            r[0]: {
                'prepared': round(float(r[1]), 1),
                'consumed': round(float(r[2]), 1),
                'wasted': round(float(r[3]), 1),
                'cost': round(float(r[4]), 2),
                'waste_pct': round((float(r[3]) / float(r[1]) * 100), 1) if float(r[1]) > 0 else 0
            }
            for r in rows
        }
        
        ordered_sessions = [s for s in session_order if s in data_map]
        return {
            'sessions': ordered_sessions,
            'prepared': [data_map[s]['prepared'] for s in ordered_sessions],
            'consumed': [data_map[s]['consumed'] for s in ordered_sessions],
            'wasted': [data_map[s]['wasted'] for s in ordered_sessions],
            'costs': [data_map[s]['cost'] for s in ordered_sessions],
            'waste_pcts': [data_map[s]['waste_pct'] for s in ordered_sessions]
        }

    @staticmethod
    def get_top_wasted_items(limit=8, start_date=None, end_date=None):
        """
        Top items with highest waste quantity and highest waste percentage.
        """
        query = db.session.query(
            FoodItem.name,
            FoodCategory.name.label('category'),
            func.sum(WasteLog.prepared_kg).label('prepared'),
            func.sum(WasteLog.wasted_kg).label('wasted'),
            func.sum(WasteLog.cost_loss).label('cost'),
            func.count(WasteLog.id).label('log_count')
        ).join(FoodItem, FoodItem.id == WasteLog.food_item_id)\
         .join(FoodCategory, FoodCategory.id == FoodItem.category_id)
         
        if start_date:
            query = query.filter(WasteLog.log_date >= start_date)
        if end_date:
            query = query.filter(WasteLog.log_date <= end_date)
            
        rows = query.group_by(FoodItem.id, FoodItem.name, FoodCategory.name)\
                    .order_by(func.sum(WasteLog.wasted_kg).desc())\
                    .limit(limit).all()
                    
        items = []
        for r in rows:
            prep = float(r.prepared)
            waste = float(r.wasted)
            pct = round((waste / prep * 100), 1) if prep > 0 else 0
            items.append({
                'name': r[0],
                'category': r[1],
                'prepared_kg': round(prep, 1),
                'wasted_kg': round(waste, 1),
                'cost_loss': round(float(r.cost), 2),
                'waste_percentage': pct,
                'log_count': int(r.log_count)
            })
            
        return items

    @staticmethod
    def get_day_of_week_patterns():
        """
        Analyze wastage trends by day of the week (Monday - Sunday).
        Uses pandas for date parsing and grouping across database engines.
        """
        logs = db.session.query(
            WasteLog.log_date,
            WasteLog.prepared_kg,
            WasteLog.consumed_kg,
            WasteLog.wasted_kg,
            WasteLog.meal_session
        ).all()
        
        if not logs:
            return {'days': [], 'avg_wasted': [], 'avg_waste_pct': []}
            
        df = pd.DataFrame([
            {
                'date': l.log_date,
                'prepared': l.prepared_kg,
                'consumed': l.consumed_kg,
                'wasted': l.wasted_kg,
                'session': l.meal_session,
                'day_name': l.log_date.strftime('%A'),
                'day_idx': l.log_date.weekday()
            }
            for l in logs
        ])
        
        # Group by day index and name
        days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        day_stats = df.groupby(['day_idx', 'day_name']).agg(
            total_prepared=('prepared', 'sum'),
            total_wasted=('wasted', 'sum'),
            avg_wasted=('wasted', 'mean'),
            record_count=('wasted', 'count')
        ).reset_index().sort_values('day_idx')
        
        day_stats['waste_pct'] = (day_stats['total_wasted'] / day_stats['total_prepared'] * 100).round(1)
        
        return {
            'days': day_stats['day_name'].tolist(),
            'avg_wasted': day_stats['avg_wasted'].round(1).tolist(),
            'total_wasted': day_stats['total_wasted'].round(1).tolist(),
            'waste_pct': day_stats['waste_pct'].tolist()
        }

    @staticmethod
    def identify_recurring_patterns():
        """
        Deep pattern detection:
        - Frequent high-waste items
        - Problematic day + session combinations
        - Surplus vs plate waste ratio
        """
        patterns = []
        
        # 1. Fetch all records into DataFrame
        logs = db.session.query(
            WasteLog.id,
            WasteLog.log_date,
            WasteLog.meal_session,
            WasteLog.food_item_id,
            WasteLog.prepared_kg,
            WasteLog.consumed_kg,
            WasteLog.wasted_kg,
            WasteLog.production_waste_kg,
            WasteLog.plate_waste_kg,
            WasteLog.waste_percentage,
            WasteLog.cost_loss,
            FoodItem.name.label('food_name'),
            FoodCategory.name.label('category_name')
        ).join(FoodItem, FoodItem.id == WasteLog.food_item_id)\
         .join(FoodCategory, FoodCategory.id == FoodItem.category_id).all()
         
        if not logs or len(logs) < 10:
            return patterns
            
        df = pd.DataFrame([{
            'id': l.id,
            'date': l.log_date,
            'day_name': l.log_date.strftime('%A'),
            'session': l.meal_session,
            'food_name': l.food_name,
            'category': l.category_name,
            'prepared': l.prepared_kg,
            'consumed': l.consumed_kg,
            'wasted': l.wasted_kg,
            'prod_waste': l.production_waste_kg,
            'plate_waste': l.plate_waste_kg,
            'waste_pct': l.waste_percentage,
            'cost': l.cost_loss
        } for l in logs])
        
        # A. Find items with chronic high waste (> 20% average waste)
        item_stats = df.groupby('food_name').agg(
            avg_waste_pct=('waste_pct', 'mean'),
            total_waste_kg=('wasted', 'sum'),
            total_cost=('cost', 'sum'),
            count=('id', 'count')
        ).reset_index()
        
        chronic_high = item_stats[(item_stats['avg_waste_pct'] >= 18.0) & (item_stats['count'] >= 5)]\
                               .sort_values('total_waste_kg', ascending=False)
                               
        for _, row in chronic_high.iterrows():
            patterns.append({
                'type': 'chronic_item_waste',
                'title': f"High Wastage Pattern: {row['food_name']}",
                'badge': 'High Item Waste',
                'severity': 'danger' if row['avg_waste_pct'] > 25 else 'warning',
                'description': (
                    f"'{row['food_name']}' has an average wastage rate of {row['avg_waste_pct']:.1f}% "
                    f"across {int(row['count'])} recorded sessions, causing {row['total_waste_kg']:.1f} kg "
                    f"of cumulative food waste (₹{row['total_cost']:,.0f} lost)."
                ),
                'action': f"Review batch size. Lower daily prep quota for {row['food_name']} by {int(row['avg_waste_pct'] * 0.7)}%."
            })
            
        # B. Day + Session peak wastage pattern
        day_session = df.groupby(['day_name', 'session']).agg(
            avg_waste_pct=('waste_pct', 'mean'),
            total_wasted=('wasted', 'sum'),
            total_prepared=('prepared', 'sum')
        ).reset_index()
        day_session['overall_waste_pct'] = (day_session['total_wasted'] / day_session['total_prepared'] * 100).round(1)
        
        peak_slots = day_session.sort_values('overall_waste_pct', ascending=False).head(3)
        for _, row in peak_slots.iterrows():
            if row['overall_waste_pct'] > 15.0:
                patterns.append({
                    'type': 'peak_slot',
                    'title': f"Peak Waste Session: {row['day_name']} {row['session']}",
                    'badge': 'Session Trend',
                    'severity': 'warning',
                    'description': (
                        f"{row['day_name']} {row['session']} experiences a high overall wastage rate of "
                        f"{row['overall_waste_pct']}%. Total waste recorded: {row['total_wasted']:.1f} kg."
                    ),
                    'action': f"Adjust catering targets specifically for {row['day_name']} {row['session']} to align with student attendance."
                })
                
        # C. Production surplus vs Plate waste root cause analysis
        total_prod = df['prod_waste'].sum()
        total_plate = df['plate_waste'].sum()
        total_waste = df['wasted'].sum()
        
        if total_waste > 0:
            prod_pct = round((total_prod / total_waste * 100), 1)
            plate_pct = round((total_plate / total_waste * 100), 1)
            
            if prod_pct > 55:
                patterns.append({
                    'type': 'root_cause_production',
                    'title': "Root Cause: Kitchen Over-Preparation",
                    'badge': 'Root Cause',
                    'severity': 'info',
                    'description': (
                        f"Kitchen surplus accounts for {prod_pct}% of all food waste ({total_prod:.1f} kg). "
                        f"Food is being cooked in quantities exceeding actual diner turnout."
                    ),
                    'action': "Implement phased cooking batches rather than single massive batch preparations."
                })
            elif plate_pct > 45:
                patterns.append({
                    'type': 'root_cause_plate',
                    'title': "Root Cause: Plate Leftovers & Portion Sizes",
                    'badge': 'Root Cause',
                    'severity': 'info',
                    'description': (
                        f"Student plate waste accounts for {plate_pct}% of total waste ({total_plate:.1f} kg). "
                        f"Diners are taking more than they can finish or leaving items unconsumed."
                    ),
                    'action': "Switch to smaller standard serving ladles and encourage 'second servings upon request'."
                })
                
        return patterns

    @staticmethod
    def generate_smart_recommendations():
        """
        Synthesize insights into smart, actionable recommendation objects.
        Stores them in SmartRecommendation table or returns them.
        """
        patterns = AnalyticsEngine.identify_recurring_patterns()
        recs = []
        
        for p in patterns:
            recs.append({
                'title': p['title'],
                'message': p['description'] + " Recommendation: " + p['action'],
                'category': 'Preparation Adjustment' if 'Preparation' in p['title'] or 'Batch' in p['action'] else 'Portion Control',
                'severity': p['severity']
            })
            
        return recs

    @staticmethod
    def get_intercollege_leaderboard():
        """
        Aggregate sustainability metrics across all registered colleges.
        """
        from models import College
        colleges = College.query.all()
        board = []
        for c in colleges:
            kpis = AnalyticsEngine.get_summary_kpis(college_id=c.id)
            waste_pct = kpis['waste_percentage']
            if waste_pct < 8.0 and kpis['total_prepared_kg'] > 0:
                grade = 'A+'
            elif waste_pct < 12.0:
                grade = 'A'
            elif waste_pct < 16.0:
                grade = 'B'
            elif waste_pct < 22.0:
                grade = 'C'
            else:
                grade = 'D'
            board.append({
                'id': c.id,
                'name': c.name,
                'code': c.code.upper(),
                'city': c.city,
                'state': c.state,
                'canteen_name': c.canteen_name,
                'prepared_kg': kpis['total_prepared_kg'],
                'consumed_kg': kpis['total_consumed_kg'],
                'wasted_kg': kpis['total_wasted_kg'],
                'waste_percentage': waste_pct,
                'cost_loss': kpis['total_cost_loss'],
                'co2_loss': kpis['total_co2_loss'],
                'grade': grade,
                'total_logs': kpis['total_logs']
            })
        # Sort by waste percentage ascending (lowest waste = 1st place!)
        board.sort(key=lambda x: (x['waste_percentage'] if x['prepared_kg'] > 0 else 999))
        for rank, item in enumerate(board, 1):
            item['rank'] = rank
        return board
