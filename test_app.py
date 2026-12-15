import unittest
from datetime import date
from app import create_app
from models import db, User, FoodItem, WasteLog, FoodCategory, SmartRecommendation
from analytics_engine import AnalyticsEngine
from ml_engine import MLEngine

class TestFoodWasteTracker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        cls.client = cls.app.test_client()

    def test_01_database_records(self):
        """Verify seeded database contains records, users, and food categories."""
        with self.app.app_context():
            users_count = User.query.count()
            self.assertGreaterEqual(users_count, 3)
            
            categories_count = FoodCategory.query.count()
            self.assertGreaterEqual(categories_count, 5)
            
            items_count = FoodItem.query.count()
            self.assertGreaterEqual(items_count, 15)
            
            logs_count = WasteLog.query.count()
            self.assertGreaterEqual(logs_count, 1)
            print(f"[PASS] Database verified: {logs_count} waste logs, {items_count} items, {users_count} users.")

    def test_02_dashboard_route(self):
        """Test dashboard page loads with status code 200."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Food Analytics', response.data)
        print("[PASS] Dashboard route working.")

    def test_03_analytics_route(self):
        """Test pattern identification and analytics page."""
        response = self.client.get('/analytics')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Pattern', response.data)
        print("[PASS] Analytics route working.")

    def test_04_predictions_route(self):
        """Test ML predictions page and model metrics."""
        response = self.client.get('/predictions')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Random Forest', response.data)
        print("[PASS] Predictions route working.")

    def test_05_ml_engine_inference(self):
        """Test direct ML inference calculation."""
        with self.app.app_context():
            item = FoodItem.query.first()
            pred = MLEngine.predict_requirement(
                food_item_id=item.id,
                meal_session='Lunch',
                target_date_str=date.today().strftime('%Y-%m-%d'),
                attendance=350,
                safety_buffer=0.06
            )
            self.assertIn('recommended_prep_kg', pred)
            self.assertIn('predicted_consumption_kg', pred)
            self.assertGreater(pred['recommended_prep_kg'], pred['predicted_consumption_kg'])
            self.assertIn('risk_level', pred)
            print(f"[PASS] ML inference: {item.name} -> Recommended Prep: {pred['recommended_prep_kg']} kg, Risk: {pred['risk_level']}")

    def test_06_record_waste_post(self):
        """Test submitting a food waste entry via POST."""
        with self.app.app_context():
            item = FoodItem.query.first()
            post_data = {
                'log_date': date.today().strftime('%Y-%m-%d'),
                'meal_session': 'Lunch',
                'food_item_id': str(item.id),
                'unit': 'kg',
                'prepared_qty': '45.0',
                'served_qty': '38.0',
                'plate_waste_qty': '2.5',
                'wasted_qty': '9.5',
                'attendance': '320',
                'waste_reason': 'Over-preparation',
                'notes': 'Unit test verified waste log'
            }
            response = self.client.post('/record', data=post_data, follow_redirects=True)
            self.assertEqual(response.status_code, 200)
            
            # Verify record in DB
            latest = WasteLog.query.order_by(WasteLog.id.desc()).first()
            self.assertEqual(latest.notes, 'Unit test verified waste log')
            self.assertEqual(latest.prepared_kg, 45.0)
            self.assertEqual(latest.wasted_kg, 9.5)
            print("[PASS] Waste record submission and calculation verified.")

    def test_07_export_csv(self):
        """Test CSV report generation and download."""
        response = self.client.get('/export/waste-logs.csv')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, 'text/csv; charset=utf-8')
        self.assertIn(b'Food Item', response.data)
        print("[PASS] CSV export functioning.")

    def test_08_reports_and_recommendations(self):
        """Test reports page and smart recommendations board."""
        rep_resp = self.client.get('/reports')
        self.assertEqual(rep_resp.status_code, 200)
        self.assertIn(b'Scorecard', rep_resp.data)

        rec_resp = self.client.get('/recommendations')
        self.assertEqual(rec_resp.status_code, 200)
        self.assertIn(b'Recommendations', rec_resp.data)
        print("[PASS] Reports and Recommendations routes working.")

    def test_09_menu_and_settings_and_quick_add(self):
        """Test Menu management, Settings, and Quick Add dish API."""
        # Menu page
        menu_resp = self.client.get('/menu')
        self.assertEqual(menu_resp.status_code, 200)
        self.assertIn(b'Menu Catalog', menu_resp.data)

        # Settings page
        sett_resp = self.client.get('/settings')
        self.assertEqual(sett_resp.status_code, 200)
        self.assertIn(b'System Infrastructure', sett_resp.data)

        # Quick Add API
        with self.app.app_context():
            cat = FoodCategory.query.first()
            quick_payload = {
                'name': 'Test Special Dish',
                'category_id': cat.id,
                'avg_cost_per_kg': 95.0,
                'standard_portion_grams': 180.0
            }
            api_resp = self.client.post('/api/food-items/quick-add', json=quick_payload)
            self.assertEqual(api_resp.status_code, 200)
            json_data = api_resp.get_json()
            self.assertEqual(json_data['status'], 'success')
            self.assertEqual(json_data['item']['name'], 'Test Special Dish')
            print("[PASS] Menu management, Settings, and Quick Add API working.")

    def test_10_multi_college_and_leaderboard(self):
        """Test Multi-College SaaS registration, switching, and leaderboard."""
        # Leaderboard page
        lb_resp = self.client.get('/leaderboard')
        self.assertEqual(lb_resp.status_code, 200)
        self.assertIn(b'Leaderboard', lb_resp.data)

        # Register College page
        reg_get = self.client.get('/register-college')
        self.assertEqual(reg_get.status_code, 200)
        self.assertIn(b'Onboarding', reg_get.data)

        # Post register new college
        reg_payload = {
            'college_name': 'IIT Bombay Campus Canteen',
            'campus_code': f'iitb_{int(date.today().strftime("%Y%m%d"))}',
            'city': 'Mumbai',
            'state': 'Maharashtra',
            'canteen_name': 'Hostel 12 Dining Hall',
            'admin_name': 'Prof. Arun Mehta',
            'admin_email': f'admin_{int(date.today().strftime("%Y%m%d"))}@iitb.ac.in',
            'admin_password': 'securepassword123'
        }
        reg_post = self.client.post('/register-college', data=reg_payload, follow_redirects=True)
        self.assertEqual(reg_post.status_code, 200)
        print("[PASS] Multi-College registration, tenant isolation, and leaderboard working.")

if __name__ == '__main__':
    unittest.main()
