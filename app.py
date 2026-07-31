from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, send_file, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import numpy as np
import pickle
import joblib
import json
import os
import re
import warnings
from functools import wraps
import secrets
import random
from io import BytesIO, StringIO
import csv
import sqlite3
from pathlib import Path
from decimal import Decimal
from config import Config
from utils.notification_service import NotificationService

try:
    from sklearn.exceptions import InconsistentVersionWarning
except ImportError:  # pragma: no cover - older sklearn fallback
    InconsistentVersionWarning = UserWarning

# Import utility modules
from utils.anomaly_detector import AnomalyDetector
from utils.cost_optimizer import CostOptimizer
from utils.carbon_tracker import CarbonTracker
from utils.weather_service import WeatherService
from utils.report_generator import ReportGenerator
from utils.scheduler import SmartScheduler

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))

# Configuration
app.config['MYSQL_HOST'] = os.environ.get('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.environ.get('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.environ.get('MYSQL_PASSWORD', 'root123')
app.config['MYSQL_DB'] = os.environ.get('MYSQL_DB', 'energy_prediction_system')
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)
app.config['SESSION_PERMANENT'] = True

# MySQL Connection URI
app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://{app.config['MYSQL_USER']}:{app.config['MYSQL_PASSWORD']}@{app.config['MYSQL_HOST']}/{app.config['MYSQL_DB']}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Import pymysql for MySQL connection
import pymysql
pymysql.install_as_MySQLdb()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / 'energy_prediction_system.db'


class MySQLCursor:
    """Custom cursor wrapper with MySQL and SQLite compatibility"""
    def __init__(self, connection, backend='mysql'):
        self.connection = connection
        self.backend = backend
        if backend == 'sqlite':
            self.cursor = connection.cursor()
        else:
            self.cursor = connection.cursor(pymysql.cursors.DictCursor)
        self.lastrowid = None

    def _normalize_query(self, query):
        normalized = query.strip()
        normalized = normalized.replace('%s', '?')
        normalized = re.sub(r'\bNOW\(\)', 'CURRENT_TIMESTAMP', normalized)
        normalized = normalized.replace('FALSE', '0').replace('TRUE', '1')
        return normalized

    def execute(self, query, params=None):
        try:
            if self.backend == 'sqlite':
                if params is None:
                    params = ()
                elif isinstance(params, dict):
                    params = tuple(params.values())
                elif isinstance(params, (list, tuple)):
                    params = tuple(params)
                else:
                    params = (params,)
                result = self.cursor.execute(self._normalize_query(query), params)
            else:
                if params is None:
                    params = []
                if isinstance(params, (list, tuple)):
                    result = self.cursor.execute(query, params)
                elif isinstance(params, dict):
                    result = self.cursor.execute(query, params)
                else:
                    result = self.cursor.execute(query)

            self.lastrowid = self.cursor.lastrowid
            return result
        except Exception as e:
            print(f"Query execution error: {e}")
            print(f"Query: {query}")
            print(f"Params: {params}")
            raise

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()

    def commit(self):
        return self.connection.commit()

    def rollback(self):
        return self.connection.rollback()

    @property
    def rowcount(self):
        return self.cursor.rowcount

    def close(self):
        self.cursor.close()


class MySQLConnection:
    """Database connection wrapper with MySQL fallback to SQLite"""
    def __init__(self, app):
        self.app = app
        self.connection = None
        self.backend = 'mysql'

    def _ensure_connection(self):
        if self.connection is None:
            try:
                self.connection = db.engine.raw_connection()
                self.backend = 'mysql'
            except Exception as e:
                print(f"⚠️ MySQL unavailable, falling back to SQLite: {e}")
                self.connection = sqlite3.connect(str(DB_PATH), check_same_thread=False)
                self.connection.row_factory = sqlite3.Row
                self.backend = 'sqlite'
                self._initialize_schema()
        return self.connection

    def _initialize_schema(self):
        if self.backend != 'sqlite':
            return

        statements = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                profile_picture TEXT,
                phone_number TEXT,
                address TEXT,
                email_verified INTEGER DEFAULT 0,
                last_login TEXT,
                member_since TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                temperature REAL,
                humidity REAL,
                hour INTEGER,
                day_of_week INTEGER,
                is_weekend INTEGER,
                appliance_usage INTEGER,
                predicted_consumption REAL,
                estimated_cost REAL,
                carbon_footprint REAL,
                weather_condition TEXT,
                accuracy_score REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                device_name TEXT NOT NULL,
                device_type TEXT,
                brand TEXT,
                model TEXT,
                wattage INTEGER,
                daily_usage_hours REAL,
                location TEXT,
                status TEXT DEFAULT 'active',
                energy_efficiency_rating TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS anomalies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                prediction_id INTEGER,
                device_id INTEGER,
                severity TEXT DEFAULT 'medium',
                anomaly_type TEXT,
                message TEXT,
                detected_value REAL,
                expected_value REAL,
                is_resolved INTEGER DEFAULT 0,
                resolved_at TEXT,
                is_solved INTEGER DEFAULT 0,
                solved_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """,
        ]

        cursor = self.connection.cursor()
        try:
            for statement in statements:
                cursor.execute(statement)
            self.connection.commit()
        finally:
            cursor.close()

    def cursor(self):
        conn = self._ensure_connection()
        return MySQLCursor(conn, self.backend)

    def commit(self):
        conn = self._ensure_connection()
        return conn.commit()

    def rollback(self):
        conn = self._ensure_connection()
        return conn.rollback()

    def close(self):
        if self.connection:
            self.connection.close()
            self.connection = None


class MySQLShim:
    """Shim for mysql.connection compatibility"""
    def __init__(self, app):
        self.connection = MySQLConnection(app)


# Custom JSON Encoder to handle Decimal objects
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)


def convert_decimals(obj):
    """Recursively convert Decimal objects to float"""
    if isinstance(obj, list):
        return [convert_decimals(item) for item in obj]
    elif isinstance(obj, dict):
        return {key: convert_decimals(value) for key, value in obj.items()}
    elif isinstance(obj, Decimal):
        return float(obj)
    return obj


# Initialize mysql shim
mysql = MySQLShim(app)

# Initialize utility classes
anomaly_detector = AnomalyDetector()
cost_optimizer = CostOptimizer()
carbon_tracker = CarbonTracker()
weather_service = WeatherService()
report_generator = ReportGenerator()
smart_scheduler = SmartScheduler()

# Load ML Models
model = None
scaler = None
model_loaded = False
EMAIL_REGEX = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'

smtp_config = {
    'server': Config.SMTP_SERVER,
    'port': Config.SMTP_PORT,
    'user': Config.SMTP_USER,
    'password': Config.SMTP_PASSWORD
}
notification_service = NotificationService(smtp_config)


def store_unresolved_alert(user_id: int, message: str, severity: str = 'high', prediction_id=None, consumption_kwh=None):
    """Persist an alert into the anomalies table so it appears in the Unresolved Alerts box.
    Prevents duplicate alerts within a time window."""
    if not message:
        return False

    message = str(message).strip()
    severity = (severity or 'high').lower()

    title = message
    if len(title) > 180:
        title = title[:177] + '...'

    dedup_minutes = 10

    cur = None
    try:
        cur = mysql.connection.cursor()

        cur.execute("""
            SELECT id
            FROM anomalies
            WHERE user_id = %s
              AND message = %s
              AND is_resolved = FALSE
              AND created_at >= DATE_SUB(NOW(), INTERVAL %s MINUTE)
            LIMIT 1
        """, (user_id, message, dedup_minutes))

        if cur.fetchone():
            return False

        cur.execute("""
            INSERT INTO anomalies (user_id, prediction_id, severity, message, title, consumption_kwh, is_resolved, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, FALSE, NOW())
        """, (user_id, prediction_id, severity, message, title, consumption_kwh))

        mysql.connection.commit()
        return True

    except Exception as e:
        print(f"⚠️ Failed to store alert: {e}")
        try:
            mysql.connection.rollback()
        except Exception:
            pass
        return False
    finally:
        if cur:
            cur.close()


def load_ml_models():
    global model, scaler, model_loaded
    model_candidates = [
        BASE_DIR / 'energy_model.pkl',
        BASE_DIR / 'models' / 'energy_model.pkl',
    ]
    scaler_candidates = [
        BASE_DIR / 'scaler.pkl',
        BASE_DIR / 'models' / 'scaler.pkl',
    ]

    model_path = next((path for path in model_candidates if path.exists()), None)
    scaler_path = next((path for path in scaler_candidates if path.exists()), None)

    try:
        if model_path is None or scaler_path is None:
            raise FileNotFoundError('Model files not found in project directory')

        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', category=InconsistentVersionWarning)
            model = joblib.load(str(model_path))
            scaler = joblib.load(str(scaler_path))

        # Re-serialize the loaded models in the current sklearn format so future starts are clean.
        joblib.dump(model, str(model_path))
        joblib.dump(scaler, str(scaler_path))

        model_loaded = True
        print(f"✅ ML Models loaded successfully from {model_path} and {scaler_path}")
    except Exception as e:
        model_loaded = False
        print(f"⚠️ Models not found. Run model_trainer.py first. Error: {e}")

# Load models on startup
load_ml_models()

# Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    """Landing page"""
    return render_template('index_enhanced.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not username or not email or not password:
            flash('All fields are required', 'danger')
            return redirect(url_for('register'))

        if not re.match(r'^[A-Za-z0-9]+$', username):
            flash('Username can only contain letters and numbers.', 'danger')
            return redirect(url_for('register'))

        if not re.match(EMAIL_REGEX, email):
            flash('Please enter a valid email address like name@gmail.com.', 'danger')
            return redirect(url_for('register'))

        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(url_for('register'))

        if len(password) < 6:
            flash('Password must be at least 6 characters', 'danger')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        cur = mysql.connection.cursor()
        try:
            cur.execute("SELECT id FROM users WHERE email = %s OR username = %s", (email, username))
            if cur.fetchone():
                flash('Username or email already exists', 'danger')
                return redirect(url_for('register'))

            cur.execute("""
                INSERT INTO users (username, email, password, role, created_at)
                VALUES (%s, %s, %s, 'user', NOW())
            """, (username, email, hashed_password))
            mysql.connection.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            mysql.connection.rollback()
            flash(f'Registration failed: {str(e)}', 'danger')
        finally:
            cur.close()

    return render_template('register_enhanced.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        if not email or not password:
            flash('Email and password are required', 'danger')
            return redirect(url_for('login'))

        cur = mysql.connection.cursor()
        try:
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cur.fetchone()

            if user and check_password_hash(user['password'], password):
                session.permanent = True
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['email'] = user['email']
                session['role'] = user['role']

                flash(f'Welcome back, {user["username"]}!', 'success')

                if user['role'] == 'admin':
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password', 'danger')
        except Exception as e:
            flash(f'Login error: {str(e)}', 'danger')
        finally:
            cur.close()

    return render_template('login_enhanced.html')

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')

        if not email:
            flash('Please enter your email address.', 'danger')
            return redirect(url_for('forgot_password'))

        if not re.match(EMAIL_REGEX, email):
            flash('Please enter a valid email address like name@gmail.com.', 'danger')
            return redirect(url_for('forgot_password'))

        smtp_user = smtp_config.get('user', '')
        smtp_pass = smtp_config.get('password', '')
        is_placeholder = (
            not smtp_user or not smtp_pass or
            'your_' in smtp_user.lower() or 'your_' in smtp_pass.lower()
        )

        if is_placeholder:
            flash('⚠️ Email system not configured. Please set SMTP_USER and SMTP_PASSWORD in .env file.', 'warning')
            return redirect(url_for('forgot_password'))

        cur = mysql.connection.cursor()
        try:
            cur.execute("SELECT id FROM users WHERE email = %s", (email,))
            user = cur.fetchone()

            if user:
                token = secrets.token_urlsafe(32)
                session.setdefault('password_reset_tokens', {})
                session['password_reset_tokens'][token] = {
                    'user_id': user['id'],
                    'email': email,
                    'expires_at': (datetime.utcnow() + timedelta(hours=1)).isoformat()
                }
                session.modified = True

                reset_link = url_for('reset_password', token=token, _external=True)
                subject = 'Smart Energy System - Password Reset Request'

                body = f"""Hello,

We received a request to reset the password for your account.

To reset your password, please visit: {reset_link}

If you did not request this, please ignore this email.

Best regards,
Smart Energy Prediction System Team"""

                sent = notification_service.send_email(email, subject, body)
                if sent:
                    flash('✅ Password reset email sent successfully!', 'success')
                else:
                    smtp_err = getattr(notification_service, 'last_error', None)
                    if smtp_err:
                        flash(f'❌ Error sending email: {smtp_err}', 'danger')
                    else:
                        flash('❌ Error sending email. Please check SMTP configuration.', 'danger')
            else:
                flash('✅ If this email is registered, a password reset link has been sent.', 'success')

            return redirect(url_for('login'))
        except Exception as e:
            flash('Unable to process password reset request. Please try again later.', 'danger')
        finally:
            cur.close()

    return render_template('forgot_password_enhanced.html')


@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    token_data = None
    tokens = session.get('password_reset_tokens', {})

    if isinstance(tokens, dict):
        token_data = tokens.get(token)

    if not token_data:
        flash('Invalid or expired reset link. Please request a new one.', 'danger')
        return redirect(url_for('forgot_password'))

    expires_at = datetime.fromisoformat(token_data['expires_at'])
    if datetime.utcnow() > expires_at:
        flash('Reset link expired. Please request a new one.', 'danger')
        try:
            tokens.pop(token, None)
            session.modified = True
        except Exception:
            pass
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if not new_password or not confirm_password:
            flash('Please fill all fields.', 'danger')
            return redirect(url_for('reset_password', token=token))

        if new_password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(url_for('reset_password', token=token))

        if len(new_password) < 6:
            flash('Password must be at least 6 characters', 'danger')
            return redirect(url_for('reset_password', token=token))

        hashed_password = generate_password_hash(new_password)
        cur = mysql.connection.cursor()
        try:
            cur.execute(
                "UPDATE users SET password = %s WHERE id = %s",
                (hashed_password, token_data['user_id'])
            )
            mysql.connection.commit()

            try:
                tokens.pop(token, None)
                session.modified = True
            except Exception:
                pass

            flash('Password updated successfully! Please login with your new password.', 'success')
            return redirect(url_for('login'))

        except Exception:
            flash('Unable to update password. Please try again later.', 'danger')
            return redirect(url_for('reset_password', token=token))

        finally:
            cur.close()

    return render_template('reset_password_enhanced.html', token=token)


@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard"""
    user_id = session['user_id']
    cur = mysql.connection.cursor()

    try:
        cur.execute("""
            SELECT
                COUNT(*) as total_predictions,
                IFNULL(AVG(predicted_consumption), 0) as avg_consumption,
                IFNULL(SUM(estimated_cost), 0) as total_cost,
                IFNULL(SUM(carbon_footprint), 0) as total_carbon
            FROM predictions
            WHERE user_id = %s
        """, (user_id,))
        stats = cur.fetchone()

        cur.execute("""
            SELECT
                DATE(created_at) as date,
                IFNULL(AVG(predicted_consumption), 0) as avg_usage,
                IFNULL(SUM(estimated_cost), 0) as daily_cost
            FROM predictions
            WHERE user_id = %s AND created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
            GROUP BY DATE(created_at)
            ORDER BY date ASC
        """, (user_id,))
        weekly_data = cur.fetchall()

        cur.execute("""
            SELECT * FROM predictions
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 5
        """, (user_id,))
        recent_predictions = cur.fetchall()

        cur.execute("SELECT IFNULL(COUNT(*), 0) as device_count FROM devices WHERE user_id = %s", (user_id,))
        device_count = cur.fetchone()

        cur.execute("""
            SELECT IFNULL(COUNT(*), 0) as alert_count
            FROM anomalies
            WHERE user_id = %s AND is_resolved = FALSE
        """, (user_id,))
        alert_count = cur.fetchone()

    except Exception as e:
        print(f"Dashboard error: {e}")
        stats = {'total_predictions': 0, 'avg_consumption': 0, 'total_cost': 0, 'total_carbon': 0}
        weekly_data = []
        recent_predictions = []
        device_count = {'device_count': 0}
        alert_count = {'alert_count': 0}
    finally:
        cur.close()

    if weekly_data:
        dates = [str(item['date']) for item in weekly_data if item['date']]
        usage_data = [float(item['avg_usage']) if item['avg_usage'] else 0 for item in weekly_data]
        cost_data = [float(item['daily_cost']) if item['daily_cost'] else 0 for item in weekly_data]
    else:
        dates = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        usage_data = [0, 0, 0, 0, 0, 0, 0]
        cost_data = [0, 0, 0, 0, 0, 0, 0]

    return render_template('dashboard_enhanced.html',
                         total_predictions=stats['total_predictions'] or 0,
                         avg_consumption=round(float(stats['avg_consumption'] or 0), 2),
                         total_cost=round(float(stats['total_cost'] or 0), 2),
                         total_carbon=round(float(stats['total_carbon'] or 0), 2),
                         device_count=device_count['device_count'] or 0,
                         alert_count=alert_count['alert_count'] or 0,
                         weekly_data=json.dumps({'dates': dates, 'usage': usage_data, 'cost': cost_data}),
                         recent_predictions=recent_predictions or [])

@app.route('/predict', methods=['GET', 'POST'])
@login_required
def predict():
    """Make energy prediction"""
    prediction_result = None
    anomaly = False

    if request.method == 'POST':
        if not model_loaded:
            error_msg = 'ML model not loaded. The model files (energy_model.pkl, scaler.pkl) may be missing. Please train the model first by running: python -m utils.model_trainer or check that model files exist in the project root.'
            # Check if this is an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': error_msg}), 503
            else:
                flash(error_msg, 'danger')
                return redirect(url_for('predict'))

        try:
            temperature = float(request.form.get('temperature'))
            humidity = float(request.form.get('humidity'))
            hour = int(request.form.get('hour'))
            day_of_week = int(request.form.get('day_of_week'))
            is_weekend = int(request.form.get('is_weekend'))
            appliance_usage = int(request.form.get('appliance_usage'))

            if not (-20 <= temperature <= 60):
                error_msg = 'Temperature must be between -20°C and 60°C'
                return jsonify({'success': False, 'message': error_msg}), 400

            if not (0 <= humidity <= 100):
                error_msg = 'Humidity must be between 0% and 100%'
                return jsonify({'success': False, 'message': error_msg}), 400

            season = 2
            occupancy = 2
            cloud_cover = 50.0
            wind_speed = 10.0

            features = np.array([[temperature, humidity, hour, day_of_week, is_weekend, appliance_usage, season, occupancy, cloud_cover, wind_speed]])

            if scaler is None:
                return jsonify({'success': False, 'message': 'Scaler not initialized. Please train the model first.'}), 503

            features_scaled = scaler.transform(features)

            if model is None:
                return jsonify({'success': False, 'message': 'Model not initialized. Please train the model first.'}), 503

            prediction = float(model.predict(features_scaled)[0])

            cost_per_kwh = 0.12
            estimated_cost = prediction * cost_per_kwh
            carbon_per_kwh = 0.233
            carbon_footprint = prediction * carbon_per_kwh

            suggestions = cost_optimizer.get_suggestions(hour, appliance_usage, prediction)

            cur = mysql.connection.cursor()
            try:
                cur.execute("""
                    INSERT INTO predictions (user_id, temperature, humidity, hour, day_of_week,
                    is_weekend, appliance_usage, predicted_consumption, estimated_cost, carbon_footprint)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (session['user_id'], temperature, humidity, hour, day_of_week,
                      is_weekend, appliance_usage, prediction, estimated_cost, carbon_footprint))
                mysql.connection.commit()
                prediction_id = cur.lastrowid

                if anomaly_detector.detect_anomaly({
                    'predicted_consumption': prediction,
                    'temperature': temperature,
                    'humidity': humidity,
                    'hour': hour
                }):
                    anomaly = True
                    alert_message = f'⚠️ Unusual high consumption detected: {prediction:.2f} kWh'
                    store_unresolved_alert(session['user_id'], alert_message, severity='high', prediction_id=prediction_id, consumption_kwh=prediction)

            finally:
                cur.close()

            prediction_result = {
                'consumption': round(prediction, 2),
                'cost': round(estimated_cost, 2),
                'carbon': round(carbon_footprint, 2),
                'suggestions': suggestions
            }

            return jsonify({
                'success': True,
                'prediction': prediction_result,
                'anomaly': anomaly
            }), 200

        except ValueError as e:
            error_msg = f'Invalid input values: {str(e)}'
            return jsonify({'success': False, 'message': error_msg}), 400
        except Exception as e:
            error_msg = f'Error making prediction: {str(e)}'
            print(f'Prediction error: {error_msg}')
            return jsonify({'success': False, 'message': error_msg}), 500

    return render_template('predict_enhanced.html', prediction=None, anomaly=False)

@app.route('/history')
@login_required
def history():
    """View prediction history"""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page
    search = request.args.get('search', '')

    cur = mysql.connection.cursor()

    try:
        query = "SELECT * FROM predictions WHERE user_id = %s"
        params = [session['user_id']]

        if search:
            query += " AND (temperature LIKE %s OR predicted_consumption LIKE %s)"
            params.append(f'%{search}%')
            params.append(f'%{search}%')

        count_query = query.replace("*", "COUNT(*) as total")
        cur.execute(count_query, tuple(params))
        total_row = cur.fetchone()
        total = total_row['total'] if total_row else 0

        query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
        params.append(per_page)
        params.append(offset)
        cur.execute(query, tuple(params))
        predictions = cur.fetchall()

    except Exception as e:
        print(f"History error: {e}")
        total = 0
        predictions = []
    finally:
        cur.close()

    total_pages = (total + per_page - 1) // per_page if total > 0 else 1

    return render_template('history_enhanced.html',
                         predictions=predictions or [],
                         current_page=page,
                         total_pages=total_pages,
                         total=total,
                         search=search)

@app.route('/api/prediction/<int:prediction_id>', methods=['GET'])
@login_required
def get_prediction_details(prediction_id):
    """Get detailed information about a prediction"""
    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            SELECT * FROM predictions
            WHERE id = %s AND user_id = %s
        """, (prediction_id, session['user_id']))

        prediction = cur.fetchone()
        if not prediction:
            return jsonify({'success': False, 'message': 'Prediction not found'}), 404

        return jsonify({
            'success': True,
            'prediction': {
                'id': prediction['id'],
                'temperature': prediction['temperature'],
                'humidity': prediction['humidity'],
                'hour': prediction['hour'],
                'day_of_week': prediction['day_of_week'],
                'is_weekend': prediction['is_weekend'],
                'appliance_usage': prediction['appliance_usage'],
                'predicted_consumption': float(prediction['predicted_consumption']),
                'estimated_cost': float(prediction['estimated_cost']),
                'carbon_footprint': float(prediction['carbon_footprint']),
                'created_at': prediction['created_at'].strftime('%Y-%m-%d %H:%M:%S') if prediction['created_at'] else 'N/A'
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error fetching prediction: {str(e)}'}), 500
    finally:
        cur.close()

@app.route('/api/prediction/<int:prediction_id>', methods=['DELETE'])
@login_required
def delete_prediction(prediction_id):
    """Delete a prediction record"""
    cur = mysql.connection.cursor()
    try:
        # Check if prediction belongs to user
        cur.execute("""
            SELECT id FROM predictions
            WHERE id = %s AND user_id = %s
        """, (prediction_id, session['user_id']))

        if not cur.fetchone():
            return jsonify({'success': False, 'message': 'Prediction not found'}), 404

        # Delete the prediction
        cur.execute("""
            DELETE FROM predictions
            WHERE id = %s AND user_id = %s
        """, (prediction_id, session['user_id']))

        mysql.connection.commit()

        return jsonify({'success': True, 'message': 'Prediction deleted successfully'})
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'success': False, 'message': f'Error deleting prediction: {str(e)}'}), 500
    finally:
        cur.close()

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile management"""
    if request.method == 'POST':
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        member_since = request.form.get("member_since", "").strip()

        if not username or not email:
            flash('Username and email are required.', 'danger')
            return redirect(url_for('profile'))

        query = """
            UPDATE users
            SET username = %s, email = %s
            WHERE id = %s
        """
        params = [username, email, session['user_id']]

        if member_since:
            try:
                parsed = datetime.fromisoformat(member_since).date()
            except ValueError:
                flash('Member Since date must be valid.', 'danger')
                return redirect(url_for('profile'))

            query_member = """
                UPDATE users
                SET member_since = %s
                WHERE id = %s
            """

            cur = mysql.connection.cursor()
            try:
                cur.execute(query_member, (parsed.isoformat(), session['user_id']))
            finally:
                cur.close()

        cur = mysql.connection.cursor()
        try:
            cur.execute(query, tuple(params))
            mysql.connection.commit()

            session['username'] = username
            session['email'] = email
            session.modified = True

            flash('Profile updated successfully!', 'success')
            return redirect(url_for('profile'))
        except Exception as e:
            flash(f"Error updating profile: {str(e)}", "danger")
        finally:
            cur.close()

    cur = mysql.connection.cursor()

    try:
        cur.execute("""
            SELECT
                IFNULL(COUNT(*), 0) as total_predictions,
                IFNULL(SUM(estimated_cost), 0) as total_savings,
                IFNULL(AVG(predicted_consumption), 0) as avg_consumption
            FROM predictions
            WHERE user_id = %s
        """, (session['user_id'],))
        stats = cur.fetchone()

        cur.execute(
            "SELECT DATE_FORMAT(COALESCE(member_since, created_at), '%%Y-%%m-%%d') as member_since "
            "FROM users WHERE id = %s",
            (session['user_id'],)
        )
        row = cur.fetchone()
        member_since = row['member_since'] if row and row.get('member_since') else ''

    except Exception as e:
        stats = {'total_predictions': 0, 'total_savings': 0, 'avg_consumption': 0}
        member_since = ''
    finally:
        cur.close()

    return render_template('profile_enhanced.html', stats=stats, member_since=member_since)

@app.route('/monitoring')
@login_required
def monitoring():
    """Real-time monitoring page"""
    return render_template('monitor.html')

# ==================== FIXED DEVICES ROUTE ====================
@app.route('/devices')
@login_required
def devices():
    """Device management page - renders HTML template"""
    user_id = session['user_id']
    cur = mysql.connection.cursor()

    try:
        cur.execute("""
            SELECT * FROM devices
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (user_id,))
        devices = cur.fetchall()
    except Exception as e:
        print(f"Devices error: {e}")
        devices = []
    finally:
        cur.close()

    return render_template('devices.html', devices=devices or [])

@app.route('/delete_device/<int:device_id>')
@login_required
def delete_device(device_id):
    cur = mysql.connection.cursor()
    cur.execute(
        "DELETE FROM devices WHERE id=%s AND user_id=%s",
        (device_id, session['user_id'])
    )
    mysql.connection.commit()
    cur.close()
    flash("Device deleted successfully!", "success")
    return redirect(url_for('devices'))

@app.route('/api/realtime_data')
@login_required
def realtime_data():
    """API endpoint for real-time data"""
    data = {
        'current_usage': round(random.uniform(0.5, 8.5), 2),
        'voltage': round(random.uniform(210, 240), 0),
        'current': round(random.uniform(2, 15), 1),
        'power_factor': round(random.uniform(0.85, 0.99), 2),
        'frequency': round(random.uniform(49.5, 50.5), 1),
        'timestamp': datetime.now().isoformat()
    }
    return jsonify(data)

@app.route('/api/today_statistics')
@login_required
def api_today_statistics():
    """API endpoint for today's statistics from predictions"""
    user_id = session['user_id']
    cur = mysql.connection.cursor()

    try:
        # Get today's statistics from predictions
        cur.execute("""
            SELECT
                IFNULL(MAX(predicted_consumption), 0) as peak_usage,
                IFNULL(AVG(predicted_consumption), 0) as avg_usage,
                IFNULL(SUM(estimated_cost), 0) as total_cost,
                IFNULL(SUM(carbon_footprint), 0) as carbon_saved,
                COUNT(*) as count
            FROM predictions
            WHERE user_id = %s
            AND DATE(created_at) = CURDATE()
        """, (user_id,))

        stats = cur.fetchone()

        data = {
            'peak_usage': float(stats['peak_usage'] or 0) if stats else 0,
            'avg_usage': float(stats['avg_usage'] or 0) if stats else 0,
            'total_cost': float(stats['total_cost'] or 0) if stats else 0,
            'carbon_saved': float(stats['carbon_saved'] or 0) if stats else 0,
            'count': int(stats['count'] or 0) if stats else 0
        }

        return jsonify(data)
    except Exception as e:
        print(f"Error fetching today's statistics: {e}")
        return jsonify({
            'peak_usage': 0,
            'avg_usage': 0,
            'total_cost': 0,
            'carbon_saved': 0,
            'count': 0,
            'error': str(e)
        }), 500
    finally:
        cur.close()

@app.route('/api/user/profile')
@login_required
def api_user_profile():
    """Return basic profile data for the frontend."""
    return jsonify({
        'username': session.get('username') or session.get('email') or 'User'
    })


@app.route('/api/user/profile/update', methods=['PUT'])
@login_required
def api_update_user_profile():
    """Update username/email for the logged-in user (AJAX endpoint)."""
    try:
        payload = request.get_json(silent=True) or {}
        username = str(payload.get('username', '')).strip()
        email = str(payload.get('email', '')).strip()

        # Optional field (not shown in UI currently, but supported)
        member_since = str(payload.get('member_since', '')).strip() if payload.get('member_since') is not None else ''

        if not username or not email:
            return jsonify({'success': False, 'message': 'Username and email are required.'}), 400

        if not re.match(r'^[A-Za-z0-9]+$', username):
            return jsonify({'success': False, 'message': 'Username can only contain letters and numbers.'}), 400

        if not re.match(EMAIL_REGEX, email):
            return jsonify({'success': False, 'message': 'Please enter a valid email address.'}), 400

        cur = mysql.connection.cursor()
        try:
            cur.execute(
                """
                UPDATE users
                SET username = %s, email = %s
                WHERE id = %s
                """,
                (username, email, session['user_id'])
            )

            # If nothing updated, treat as not found
            if cur.rowcount == 0:
                mysql.connection.rollback()
                return jsonify({'success': False, 'message': 'User not found.'}), 404

            # Optional member_since update
            if member_since:
                try:
                    parsed = datetime.fromisoformat(member_since).date()
                except ValueError:
                    mysql.connection.rollback()
                    return jsonify({'success': False, 'message': 'Member Since date must be valid.'}), 400

                cur.execute(
                    """
                    UPDATE users
                    SET member_since = %s
                    WHERE id = %s
                    """,
                    (parsed.isoformat(), session['user_id'])
                )

            mysql.connection.commit()

        except Exception as e:
            mysql.connection.rollback()
            return jsonify({'success': False, 'message': f'Error updating profile: {str(e)}'}), 500
        finally:
            cur.close()

        # Update session so UI can reflect instantly
        session['username'] = username
        session['email'] = email
        session.modified = True

        return jsonify({
            'success': True,
            'message': 'Profile updated successfully!',
            'profile': {
                'username': username,
                'email': email
            }
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'message': f'Unexpected error: {str(e)}'}), 500


@app.route('/api/devices', methods=['GET', 'POST'])
@login_required
def api_devices():
    """API endpoint to list or add user devices."""
    if request.method == 'POST':
        device_name = request.form.get('device_name')
        device_type = request.form.get('device_type')
        wattage = request.form.get('wattage')

        if not device_name or not wattage:
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400

        cur = mysql.connection.cursor()
        try:
            cur.execute("""
                INSERT INTO devices (user_id, device_name, device_type, wattage, status)
                VALUES (%s, %s, %s, %s, 'active')
            """, (session['user_id'], device_name, device_type, wattage))
            mysql.connection.commit()
            device_id = cur.lastrowid
            return jsonify({'success': True, 'device_id': device_id}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
        finally:
            cur.close()

    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            SELECT * FROM devices
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (session['user_id'],))
        devices = cur.fetchall()
        return jsonify(convert_decimals(devices))
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        cur.close()

@app.route('/api/devices/<int:device_id>/toggle', methods=['POST'])
@login_required
def api_toggle_device(device_id):
    """Toggle the active status of a device."""
    cur = mysql.connection.cursor()
    try:
        cur.execute("SELECT status FROM devices WHERE id = %s AND user_id = %s", (device_id, session['user_id']))
        device = cur.fetchone()
        if not device:
            return jsonify({'success': False, 'error': 'Device not found'}), 404

        new_status = 'inactive' if device['status'] == 'active' else 'active'
        cur.execute("UPDATE devices SET status = %s WHERE id = %s AND user_id = %s", (new_status, device_id, session['user_id']))
        mysql.connection.commit()
        return jsonify({'success': True, 'status': new_status})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        cur.close()

@app.route('/api/devices/<int:device_id>', methods=['DELETE', 'PUT'])
@login_required
def api_delete_or_update_device(device_id):
    """Delete or update a device."""
    if request.method == 'DELETE':
        cur = mysql.connection.cursor()
        try:
            cur.execute("DELETE FROM devices WHERE id = %s AND user_id = %s", (device_id, session['user_id']))
            mysql.connection.commit()
            return jsonify({'success': True})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
        finally:
            cur.close()

    elif request.method == 'PUT':
        """Update a device."""
        # Accept both JSON and form data
        if request.is_json:
            data = request.get_json()
            device_name = data.get('device_name')
            device_type = data.get('device_type')
            wattage = data.get('wattage')
        else:
            device_name = request.form.get('device_name')
            device_type = request.form.get('device_type')
            wattage = request.form.get('wattage')

        if not device_name or not wattage:
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400

        try:
            wattage = int(wattage)
        except (ValueError, TypeError):
            return jsonify({'success': False, 'error': 'Wattage must be a valid number'}), 400

        cur = mysql.connection.cursor()
        try:
            cur.execute("""
                UPDATE devices
                SET device_name = %s, device_type = %s, wattage = %s
                WHERE id = %s AND user_id = %s
            """, (device_name, device_type, wattage, device_id, session['user_id']))
            mysql.connection.commit()

            if cur.rowcount == 0:
                return jsonify({'success': False, 'error': 'Device not found'}), 404

            return jsonify({'success': True, 'message': 'Device updated successfully'})
        except Exception as e:
            mysql.connection.rollback()
            print(f"Device update error: {e}")
            return jsonify({'success': False, 'error': str(e)}), 500
        finally:
            cur.close()


@app.route('/api/schedules', methods=['POST', 'GET'])
@login_required
def api_schedules():
    """API endpoint to create or list schedules."""
    if request.method == 'POST':
        # Accept both JSON and form data
        if request.is_json:
            data = request.get_json()
            device_id = data.get('device_id')
            start_time = data.get('start_time')
            end_time = data.get('end_time')
            days = data.get('days_of_week')
        else:
            device_id = request.form.get('device_id')
            start_time = request.form.get('start_time')
            end_time = request.form.get('end_time')
            days = request.form.get('days_of_week')

        if not device_id or not start_time or not end_time:
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400

        cur = mysql.connection.cursor()
        try:
            cur.execute("""
                INSERT INTO schedules (user_id, device_id, start_time, end_time, days_of_week, is_active)
                VALUES (%s, %s, %s, %s, %s, 1)
            """, (session['user_id'], device_id, start_time, end_time, days))
            mysql.connection.commit()
            schedule_id = cur.lastrowid
            return jsonify({'success': True, 'schedule_id': schedule_id, 'message': 'Schedule created successfully'}), 201
        except Exception as e:
            mysql.connection.rollback()
            print(f"Schedule creation error: {e}")
    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            SELECT s.*, d.device_name, d.device_type
            FROM schedules s
            JOIN devices d ON s.device_id = d.id
            WHERE s.user_id = %s
            ORDER BY s.created_at DESC
        """, (session['user_id'],))
        schedules = cur.fetchall()
        return jsonify(convert_decimals(schedules))
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        cur.close()


@app.route('/api/schedules/<int:schedule_id>', methods=['PUT', 'DELETE'])
@login_required
def api_schedule_update_delete(schedule_id):
    """API endpoint to update or delete a schedule."""
    if request.method == 'DELETE':
        cur = mysql.connection.cursor()
        try:
            cur.execute("DELETE FROM schedules WHERE id = %s AND user_id = %s", (schedule_id, session['user_id']))
            mysql.connection.commit()
            if cur.rowcount == 0:
                return jsonify({'success': False, 'error': 'Schedule not found'}), 404
            return jsonify({'success': True, 'message': 'Schedule deleted successfully'})
        except Exception as e:
            mysql.connection.rollback()
            return jsonify({'success': False, 'error': str(e)}), 500
        finally:
            cur.close()

    elif request.method == 'PUT':
        """Update a schedule."""
        if request.is_json:
            data = request.get_json()
            device_id = data.get('device_id')
            start_time = data.get('start_time')
            end_time = data.get('end_time')
            days_of_week = data.get('days_of_week')
        else:
            device_id = request.form.get('device_id')
            start_time = request.form.get('start_time')
            end_time = request.form.get('end_time')
            days_of_week = request.form.get('days_of_week')

        if not device_id or not start_time or not end_time:
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400

        cur = mysql.connection.cursor()
        try:
            cur.execute("""
                UPDATE schedules
                SET device_id = %s, start_time = %s, end_time = %s, days_of_week = %s, updated_at = NOW()
                WHERE id = %s AND user_id = %s
            """, (device_id, start_time, end_time, days_of_week, schedule_id, session['user_id']))
            mysql.connection.commit()

            if cur.rowcount == 0:
                return jsonify({'success': False, 'error': 'Schedule not found'}), 404

            return jsonify({'success': True, 'message': 'Schedule updated successfully'})
        except Exception as e:
            mysql.connection.rollback()
            return jsonify({'success': False, 'error': str(e)}), 500
        finally:
            cur.close()


@app.route('/schedule', methods=['GET', 'POST'])
@login_required
def schedule():
    """Smart scheduling"""
    if request.method == 'POST':
        device_id = request.form.get('device_id')
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        days = ','.join(request.form.getlist('days'))

        cur = mysql.connection.cursor()
        try:
            cur.execute("""
                INSERT INTO schedules (user_id, device_id, start_time, end_time, days_of_week, is_active)
                VALUES (%s, %s, %s, %s, %s, 1)
            """, (session['user_id'], device_id, start_time, end_time, days))
            mysql.connection.commit()
            flash('Schedule created successfully!', 'success')
        except Exception as e:
            flash(f'Error creating schedule: {str(e)}', 'danger')
        finally:
            cur.close()

        return redirect(url_for('schedule'))

    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            SELECT s.*, d.device_name, d.device_type
            FROM schedules s
            JOIN devices d ON s.device_id = d.id
            WHERE s.user_id = %s
            ORDER BY s.created_at DESC
        """, (session['user_id'],))
        schedules = cur.fetchall()

        cur.execute("SELECT * FROM devices WHERE user_id = %s ORDER BY device_name", (session['user_id'],))
        devices = cur.fetchall()
    except Exception as e:
        schedules = []
        devices = []
    finally:
        cur.close()

    return render_template('schedule.html', schedules=schedules or [], devices=devices or [])

@app.route('/budget', methods=['GET', 'POST'])
@login_required
def budget():
    """Budget planning"""
    if request.method == 'POST':
        monthly_budget = float(request.form.get('monthly_budget'))

        cur = mysql.connection.cursor()
        try:
            cur.execute("""
                INSERT INTO budgets (user_id, monthly_budget, month_year)
                VALUES (%s, %s, DATE_FORMAT(NOW(), '%%Y-%%m'))
                ON DUPLICATE KEY UPDATE monthly_budget = %s
            """, (session['user_id'], monthly_budget, monthly_budget))
            mysql.connection.commit()
            flash('Budget updated successfully!', 'success')
        except Exception as e:
            flash(f'Error updating budget: {str(e)}', 'danger')
        finally:
            cur.close()

        return redirect(url_for('budget'))

    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            SELECT * FROM budgets
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (session['user_id'],))
        budget = cur.fetchone()

        cur.execute("""
            SELECT
                IFNULL(SUM(estimated_cost), 0) as spent,
                COUNT(*) as predictions_count
            FROM predictions
            WHERE user_id = %s
            AND MONTH(created_at) = MONTH(CURRENT_DATE())
            AND YEAR(created_at) = YEAR(CURRENT_DATE())
        """, (session['user_id'],))
        current = cur.fetchone()
    except Exception as e:
        budget = None
        current = {'spent': 0}
    finally:
        cur.close()

    spent = float(current['spent']) if current and current['spent'] else 0
    budget_amount = float(budget['monthly_budget']) if budget else 500
    remaining = budget_amount - spent
    percentage = (spent / budget_amount) * 100 if budget_amount > 0 else 0

    return render_template('budget.html',
                         budget=budget,
                         spent=round(spent, 2),
                         remaining=round(remaining, 2),
                         percentage=round(percentage, 2))

# ==================== ALERTS SYSTEM ====================












@app.route('/export/<format>')
@login_required
def export_data(format):
    """Export prediction data"""
    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            SELECT created_at as date, temperature, humidity, hour, day_of_week,
                   predicted_consumption as consumption, estimated_cost as cost,
                   carbon_footprint as carbon
            FROM predictions
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (session['user_id'],))
        data = cur.fetchall()
    except Exception as e:
        data = []
    finally:
        cur.close()

    if format == 'csv':
        output = StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=['date', 'temperature', 'humidity', 'hour', 'day_of_week', 'consumption', 'cost', 'carbon'])
            writer.writeheader()
            for row in data:
                writer.writerow(row)
        else:
            output.write("No data available")

        response = app.response_class(
            response=output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment;filename=energy_predictions.csv'}
        )
        return response

    elif format == 'json':
        return jsonify(data)

    flash('Invalid export format', 'danger')
    return redirect(url_for('history'))

@app.route('/analytics')
@login_required
def analytics():
    """Advanced analytics page"""
    user_id = session['user_id']
    period = request.args.get('period', 'month')

    cur = mysql.connection.cursor()

    if period == 'week':
        date_filter = "created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)"
    elif period == 'month':
        date_filter = "created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)"
    elif period == 'year':
        date_filter = "created_at >= DATE_SUB(NOW(), INTERVAL 365 DAY)"
    else:
        date_filter = "1=1"

    try:
        cur.execute(f"""
            SELECT
                hour,
                IFNULL(AVG(predicted_consumption), 0) as avg_consumption,
                COUNT(*) as predictions_count
            FROM predictions
            WHERE user_id = %s AND {date_filter}
            GROUP BY hour
            ORDER BY hour
        """, (user_id,))
        hourly_pattern = cur.fetchall()

        cur.execute(f"""
            SELECT
                day_of_week,
                IFNULL(AVG(predicted_consumption), 0) as avg_consumption
            FROM predictions
            WHERE user_id = %s AND {date_filter}
            GROUP BY day_of_week
            ORDER BY day_of_week
        """, (user_id,))
        daily_pattern = cur.fetchall()

        cur.execute(f"""
            SELECT
                temperature,
                predicted_consumption
            FROM predictions
            WHERE user_id = %s AND {date_filter}
            ORDER BY temperature
        """, (user_id,))
        temp_correlation = cur.fetchall()

    except Exception as e:
        hourly_pattern = []
        daily_pattern = []
        temp_correlation = []
    finally:
        cur.close()

    return render_template('analytics.html',
                         hourly_pattern=json.dumps(convert_decimals(hourly_pattern or []), cls=DecimalEncoder),
                         daily_pattern=json.dumps(convert_decimals(daily_pattern or []), cls=DecimalEncoder),
                         temp_correlation=json.dumps(convert_decimals(temp_correlation or []), cls=DecimalEncoder),
                         period=period)

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Admin dashboard"""
    cur = mysql.connection.cursor()

    try:
        cur.execute("SELECT IFNULL(COUNT(*), 0) as total FROM users")
        total_users = cur.fetchone()

        cur.execute("SELECT IFNULL(COUNT(*), 0) as total FROM predictions")
        total_predictions = cur.fetchone()

        cur.execute("SELECT IFNULL(COUNT(*), 0) as total FROM anomalies WHERE is_resolved = FALSE")
        active_anomalies = cur.fetchone()

        cur.execute("""
            SELECT DATE(created_at) as date, COUNT(*) as count
            FROM predictions
            GROUP BY DATE(created_at)
            ORDER BY date DESC
            LIMIT 7
        """)
        daily_activity = cur.fetchall()

        cur.execute("""
            SELECT
                u.username,
                IFNULL(COUNT(p.id), 0) as prediction_count,
                IFNULL(AVG(p.predicted_consumption), 0) as avg_consumption
            FROM users u
            LEFT JOIN predictions p ON u.id = p.user_id
            WHERE u.role = 'user'
            GROUP BY u.id
            ORDER BY prediction_count DESC
            LIMIT 10
        """)
        user_stats = cur.fetchall()

    except Exception as e:
        total_users = {'total': 0}
        total_predictions = {'total': 0}
        active_anomalies = {'total': 0}
        daily_activity = []
        user_stats = []
    finally:
        cur.close()

    daily_activity = [{'date': str(item['date']), 'count': int(item['count'])} for item in daily_activity] if daily_activity else []

    return render_template('admin_dashboard.html',
                         total_users=total_users['total'] if total_users else 0,
                         total_predictions=total_predictions['total'] if total_predictions else 0,
                         active_anomalies=active_anomalies['total'] if active_anomalies else 0,
                         daily_activity=json.dumps(convert_decimals(daily_activity or []), cls=DecimalEncoder),
                         user_stats=user_stats or [])

# Initialize database tables
def init_database():
    """Create database tables if they don't exist"""
    try:
        cur = mysql.connection.cursor()
        backend = getattr(mysql.connection, 'backend', 'mysql')

        if backend == 'sqlite':
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT DEFAULT 'user',
                    profile_picture TEXT,
                    phone_number TEXT,
                    address TEXT,
                    email_verified INTEGER DEFAULT 0,
                    last_login TEXT,
                    member_since TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    temperature REAL,
                    humidity REAL,
                    hour INTEGER,
                    day_of_week INTEGER,
                    is_weekend INTEGER,
                    appliance_usage INTEGER,
                    predicted_consumption REAL,
                    estimated_cost REAL,
                    carbon_footprint REAL,
                    weather_condition TEXT,
                    accuracy_score REAL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS devices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    device_name TEXT NOT NULL,
                    device_type TEXT,
                    brand TEXT,
                    model TEXT,
                    wattage INTEGER,
                    daily_usage_hours REAL,
                    location TEXT,
                    status TEXT DEFAULT 'active',
                    energy_efficiency_rating TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS schedules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    device_id INTEGER NOT NULL,
                    start_time TEXT,
                    end_time TEXT,
                    days_of_week TEXT,
                    repeat_type TEXT DEFAULT 'daily',
                    is_active INTEGER DEFAULT 1,
                    priority INTEGER DEFAULT 1,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS anomalies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    prediction_id INTEGER,
                    device_id INTEGER,
                    severity TEXT DEFAULT 'medium',
                    anomaly_type TEXT,
                    message TEXT,
                    detected_value REAL,
                    expected_value REAL,
                    is_resolved INTEGER DEFAULT 0,
                    resolved_at TEXT,
                    is_solved INTEGER DEFAULT 0,
                    solved_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (prediction_id) REFERENCES predictions(id) ON DELETE SET NULL,
                    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE SET NULL
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS notification_preferences (
                    user_id INTEGER PRIMARY KEY,
                    email_alerts_enabled INTEGER DEFAULT 1,
                    push_alerts_enabled INTEGER DEFAULT 0,
                    sms_alerts_enabled INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    monthly_budget REAL,
                    monthly_limit REAL,
                    category TEXT DEFAULT 'general',
                    month_year TEXT NOT NULL,
                    alert_threshold REAL DEFAULT 80.00,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                INSERT INTO notification_preferences (user_id, email_alerts_enabled, push_alerts_enabled, sms_alerts_enabled)
                SELECT id, 1, 0, 0
                FROM users
                WHERE NOT EXISTS (
                    SELECT 1 FROM notification_preferences np WHERE np.user_id = users.id
                )
            """)
        else:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    username VARCHAR(100) UNIQUE NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    role ENUM('user', 'admin') DEFAULT 'user',
                    member_since DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    user_id INT NOT NULL,
                    temperature DECIMAL(5,2),
                    humidity DECIMAL(5,2),
                    hour INT,
                    day_of_week INT,
                    is_weekend BOOLEAN,
                    appliance_usage INT,
                    predicted_consumption DECIMAL(10,2),
                    estimated_cost DECIMAL(10,2),
                    carbon_footprint DECIMAL(10,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS devices (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    user_id INT NOT NULL,
                    device_name VARCHAR(100),
                    device_type VARCHAR(50),
                    wattage INT,
                    status ENUM('active', 'inactive') DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS schedules (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    user_id INT NOT NULL,
                    device_id INT NOT NULL,
                    start_time TIME,
                    end_time TIME,
                    days_of_week VARCHAR(50),
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS anomalies (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    user_id INT NOT NULL,
                    prediction_id INT,
                    severity ENUM('low', 'medium', 'high') DEFAULT 'medium',
                    message TEXT,
                    title VARCHAR(255),
                    consumption_kwh DECIMAL(10,2),
                    is_resolved BOOLEAN DEFAULT FALSE,
                    resolved_at TIMESTAMP NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (prediction_id) REFERENCES predictions(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS notification_preferences (
                    user_id INT PRIMARY KEY,
                    email_alerts_enabled BOOLEAN DEFAULT TRUE,
                    push_alerts_enabled BOOLEAN DEFAULT FALSE,
                    sms_alerts_enabled BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

            cur.execute("""
                INSERT INTO notification_preferences (user_id, email_alerts_enabled, push_alerts_enabled, sms_alerts_enabled)
                SELECT id, TRUE, FALSE, FALSE
                FROM users
                WHERE NOT EXISTS (
                    SELECT 1 FROM notification_preferences np WHERE np.user_id = users.id
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS budgets (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    user_id INT NOT NULL,
                    monthly_budget DECIMAL(10,2),
                    month_year VARCHAR(7),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_user_month (user_id, month_year),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)

        cur.execute("SELECT id FROM users WHERE email = 'admin@energyprediction.com'")
        admin_result = cur.fetchone()
        if not admin_result:
            admin_password = generate_password_hash('admin123')
            cur.execute("""
                INSERT INTO users (username, email, password, role)
                VALUES ('admin', 'admin@energyprediction.com', %s, 'admin')
            """, (admin_password,))
            admin_id = cur.lastrowid
        else:
            admin_id = admin_result['id'] if isinstance(admin_result, dict) else admin_result[0]

        cur.execute("SELECT COUNT(*) as count FROM devices WHERE user_id = ?", (admin_id,))
        device_count = cur.fetchone()
        if device_count and (device_count['count'] if isinstance(device_count, dict) else device_count[0]) == 0:
            sample_devices = [
                ('AC Unit', 'Air Conditioner', 3500),
                ('Refrigerator', 'Refrigerator', 150),
                ('Water Heater', 'Heater', 4000),
                ('Washing Machine', 'Washing Machine', 2000),
                ('Dishwasher', 'Other', 1800),
                ('Television', 'Television', 100),
                ('Lighting', 'Lighting', 500),
            ]
            for device_name, device_type, wattage in sample_devices:
                cur.execute("""
                    INSERT INTO devices (user_id, device_name, device_type, wattage, status)
                    VALUES (?, ?, ?, ?, 'active')
                """, (admin_id, device_name, device_type, wattage))

        mysql.connection.commit()
        cur.close()
        print("✅ Database initialized successfully!")
        print("📝 Admin credentials: admin@energyprediction.com / admin123")

    except Exception as e:
        print(f"⚠️ Database initialization error: {e}")


# Run the app
if __name__ == '__main__':
    with app.app_context():
        init_database()

    print("\n" + "="*50)
    print("🚀 Starting Energy Prediction System...")
    print("="*50)
    print("\n📱 Access the application at: http://localhost:5000")
    print("📱 Alerts Dashboard: http://localhost:5000/alerts-page")
    print("📱 Devices Management: http://localhost:5000/devices")
    print("="*50)
    debug_mode = os.getenv('FLASK_DEBUG', os.getenv('DEBUG', 'false')).lower() in {'1', 'true', 'yes', 'on'}
    app.run(host='0.0.0.0', port=5000, debug=debug_mode)