import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'smart-food-waste-tracker-secret-key-2026')
    
    # Database Configuration:
    # Set DATABASE_URL or individual MYSQL_* environment variables to use MySQL.
    # Defaults to local SQLite database 'food_waste.db' for seamless out-of-the-box execution.
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'food_waste_tracker')
    
    # Check if explicitly requested to use MySQL or external DATABASE_URL
    USE_MYSQL = os.environ.get('USE_MYSQL', 'false').lower() in ('true', '1', 'yes')
    raw_db_url = os.environ.get('DATABASE_URL')
    
    if raw_db_url:
        # Standardize PostgreSQL URL for SQLAlchemy if provided by cloud platforms
        if raw_db_url.startswith('postgres://'):
            raw_db_url = raw_db_url.replace('postgres://', 'postgresql://', 1)
        SQLALCHEMY_DATABASE_URI = raw_db_url
    elif USE_MYSQL:
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
        )
    else:
        # Default SQLite database path
        BASE_DIR = os.path.abspath(os.path.dirname(__file__))
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'food_waste.db')}"
        
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Environmental & Financial Estimation Parameters
    AVG_CO2E_PER_KG_FOOD = 2.5   # 2.5 kg CO2e per kg food waste (FAO average)
    AVG_WATER_LITERS_PER_KG = 200 # Approx 200 liters embedded water per kg food
