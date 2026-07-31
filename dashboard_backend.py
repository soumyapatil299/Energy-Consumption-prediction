"""
Energy Dashboard Backend Integration
Flask routes for serving dashboard data (Daily, Weekly, Hourly views)
Integrate this with your existing Flask app
"""

from flask import jsonify
from datetime import datetime, timedelta
from sqlalchemy import func
import json

# Assuming you have these imports from your existing app
# from app import app
# from models import Prediction, Device, EnergyReading

# ============================================================
# SAMPLE IMPLEMENTATION - Adapt to your database structure
# ============================================================

def get_daily_data(days=30):
    """
    Fetch last 30 days of energy consumption data
    Returns data structured for daily view charts
    """
    try:
        # Example query - adjust to your data model
        # readings = EnergyReading.query.filter(
        #     EnergyReading.created_at >= datetime.now() - timedelta(days=days)
        # ).all()

        # For demo, return sample data
        daily_data = {
            'dates': [(datetime.now() - timedelta(days=29-i)).strftime('%m/%d')
                      for i in range(30)],
            'consumption': [14.2, 15.1, 13.8, 14.5, 16.2, 15.9, 14.1, 13.5, 15.8, 16.5,
                           14.9, 15.3, 16.1, 14.7, 13.9, 15.2, 14.8, 16.3, 15.6, 14.4,
                           15.7, 16.0, 14.2, 13.6, 15.9, 14.5, 16.2, 15.1, 14.9, 15.4],
            'hvac': [5.2, 5.5, 4.8, 5.1, 6.2, 5.9, 5.1, 4.5, 5.8, 6.5,
                    5.4, 5.3, 6.1, 5.2, 4.9, 5.2, 5.3, 6.3, 5.6, 5.4,
                    5.7, 6.0, 5.2, 4.6, 5.9, 5.5, 6.2, 5.1, 5.4, 5.4],
            'lighting': [2.1, 2.2, 2.0, 2.1, 2.3, 2.2, 2.0, 1.9, 2.2, 2.3,
                        2.1, 2.2, 2.3, 2.0, 1.9, 2.1, 2.0, 2.2, 2.1, 2.0,
                        2.2, 2.1, 2.1, 1.8, 2.2, 2.0, 2.1, 2.2, 2.1, 2.0],
            'appliances': [4.5, 4.8, 4.5, 4.6, 5.1, 4.9, 4.5, 4.3, 4.8, 5.2,
                          4.7, 4.8, 5.0, 4.7, 4.6, 4.8, 4.8, 4.9, 5.0, 4.6,
                          4.9, 5.0, 4.5, 4.5, 5.0, 4.5, 5.0, 4.9, 4.7, 5.0]
        }

        return daily_data
    except Exception as e:
        print(f"Error fetching daily data: {e}")
        return None


def get_weekly_data(weeks=5):
    """
    Fetch last 5 weeks of energy consumption data
    Returns data structured for weekly view charts
    """
    try:
        weekly_data = {
            'weeks': [f'Week {i}' for i in range(1, weeks + 1)],
            'consumption': [102.5, 108.3, 98.7, 105.2, 104.8],
            'previousYearData': [95.3, 101.2, 92.5, 98.6, 99.2],
            'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
            'currentWeek': [14.2, 15.1, 13.8, 14.5, 16.2, 15.9, 14.1],
            'previousWeek': [13.8, 14.5, 13.2, 14.0, 15.8, 15.2, 13.5]
        }

        return weekly_data
    except Exception as e:
        print(f"Error fetching weekly data: {e}")
        return None


def get_hourly_data():
    """
    Fetch current day's hourly energy consumption data
    Returns data structured for hourly view charts
    """
    try:
        hourly_data = {
            'hours': [f'{i}:00' for i in range(24)],
            'consumption': [1.2, 0.9, 0.8, 0.7, 1.1, 2.3, 3.5, 4.2, 4.8, 4.5, 4.2, 4.0,
                           3.8, 3.5, 3.2, 3.8, 5.2, 6.1, 6.5, 5.9, 5.2, 4.8, 3.2, 2.1],
            'hvac': [0.5, 0.3, 0.2, 0.1, 0.4, 1.1, 1.8, 2.2, 2.5, 2.3, 2.0, 1.8,
                    1.6, 1.4, 1.2, 1.6, 2.8, 3.5, 3.8, 3.5, 2.8, 2.5, 1.5, 0.8],
            'appliances': [0.5, 0.4, 0.4, 0.4, 0.5, 0.8, 1.2, 1.5, 1.8, 1.8, 1.8, 1.7,
                          1.6, 1.5, 1.5, 1.6, 1.8, 1.9, 1.9, 1.8, 1.8, 1.6, 1.2, 0.9],
            'lighting': [0.2, 0.2, 0.2, 0.2, 0.2, 0.4, 0.5, 0.5, 0.5, 0.4, 0.4, 0.5,
                        0.6, 0.6, 0.5, 0.6, 0.6, 0.7, 0.8, 0.6, 0.6, 0.7, 0.5, 0.4]
        }

        return hourly_data
    except Exception as e:
        print(f"Error fetching hourly data: {e}")
        return None


def calculate_metrics(daily_data, weekly_data, hourly_data):
    """
    Calculate key metrics for display
    """
    metrics = {
        'daily': {
            'peakHour': '6:00 PM',
            'efficiencyDay': 'Monday',
            'avgConsumption': f"{sum(daily_data['consumption']) / len(daily_data['consumption']):.1f} kWh",
            'trend': '+2.3%'
        },
        'weekly': {
            'peakHour': 'Thursday',
            'efficiencyDay': 'Monday',
            'avgConsumption': f"{sum(weekly_data['consumption']) / len(weekly_data['consumption']):.1f} kWh",
            'trend': '-1.2%'
        },
        'hourly': {
            'peakHour': '6:00 PM',
            'efficiencyDay': '3:00 AM',
            'avgConsumption': f"{sum(hourly_data['consumption']) / len(hourly_data['consumption']):.1f} kWh",
            'trend': '+0.8%'
        }
    }

    return metrics


# ============================================================
# FLASK ROUTES
# ============================================================

def register_dashboard_routes(app):
    """
    Register all dashboard routes to your Flask app
    Call this in your main app initialization:
    register_dashboard_routes(app)
    """

    @app.route('/api/dashboard-data')
    def get_dashboard_data():
        """
        Main endpoint to fetch all dashboard data
        Returns: JSON with daily, weekly, and hourly data
        """
        try:
            daily = get_daily_data()
            weekly = get_weekly_data()
            hourly = get_hourly_data()

            if not all([daily, weekly, hourly]):
                return jsonify({
                    'error': 'Failed to fetch dashboard data'
                }), 500

            return jsonify({
                'daily': daily,
                'weekly': weekly,
                'hourly': hourly,
                'metrics': calculate_metrics(daily, weekly, hourly)
            })

        except Exception as e:
            print(f"Error in get_dashboard_data: {e}")
            return jsonify({'error': str(e)}), 500


    @app.route('/api/dashboard-data/daily')
    def get_daily_dashboard_data():
        """Endpoint to fetch only daily data"""
        try:
            daily = get_daily_data()
            return jsonify({'daily': daily})
        except Exception as e:
            return jsonify({'error': str(e)}), 500


    @app.route('/api/dashboard-data/weekly')
    def get_weekly_dashboard_data():
        """Endpoint to fetch only weekly data"""
        try:
            weekly = get_weekly_data()
            return jsonify({'weekly': weekly})
        except Exception as e:
            return jsonify({'error': str(e)}), 500


    @app.route('/api/dashboard-data/hourly')
    def get_hourly_dashboard_data():
        """Endpoint to fetch only hourly data"""
        try:
            hourly = get_hourly_data()
            return jsonify({'hourly': hourly})
        except Exception as e:
            return jsonify({'error': str(e)}), 500


    @app.route('/api/dashboard-data/range', methods=['POST'])
    def get_dashboard_data_range():
        """
        Fetch data for a custom date range
        POST data: {
            "start_date": "2024-01-01",
            "end_date": "2024-01-31",
            "view": "daily"  # or "weekly", "hourly"
        }
        """
        try:
            from flask import request

            data = request.get_json()
            start_date = data.get('start_date')
            end_date = data.get('end_date')
            view = data.get('view', 'daily')

            # Validate dates
            if not start_date or not end_date:
                return jsonify({'error': 'Missing date range'}), 400

            # Fetch data based on view type
            if view == 'daily':
                result = get_daily_data()
            elif view == 'weekly':
                result = get_weekly_data()
            elif view == 'hourly':
                result = get_hourly_data()
            else:
                return jsonify({'error': 'Invalid view type'}), 400

            return jsonify({view: result})

        except Exception as e:
            return jsonify({'error': str(e)}), 500


# ============================================================
# ENHANCED DATA FETCHING WITH DATABASE QUERIES
# ============================================================

def get_daily_data_from_db(days=30, user_id=None):
    """
    Fetch daily data from database (uncomment and adapt to your models)
    """
    # from app import db
    # from models import EnergyReading
    # from sqlalchemy import func
    #
    # try:
    #     query = db.session.query(
    #         func.date(EnergyReading.timestamp).label('date'),
    #         func.sum(EnergyReading.consumption).label('total'),
    #         func.sum(EnergyReading.hvac).label('hvac'),
    #         func.sum(EnergyReading.lighting).label('lighting'),
    #         func.sum(EnergyReading.appliances).label('appliances')
    #     ).filter(
    #         EnergyReading.timestamp >= datetime.now() - timedelta(days=days)
    #     )
    #
    #     if user_id:
    #         query = query.filter(EnergyReading.user_id == user_id)
    #
    #     results = query.group_by(func.date(EnergyReading.timestamp)).all()
    #
    #     return {
    #         'dates': [str(r.date) for r in results],
    #         'consumption': [float(r.total or 0) for r in results],
    #         'hvac': [float(r.hvac or 0) for r in results],
    #         'lighting': [float(r.lighting or 0) for r in results],
    #         'appliances': [float(r.appliances or 0) for r in results]
    #     }
    # except Exception as e:
    #     print(f"Database error: {e}")
    #     return None
    pass


def get_weekly_data_from_db(weeks=5, user_id=None):
    """
    Fetch weekly data from database (uncomment and adapt to your models)
    """
    # from app import db
    # from models import EnergyReading
    # from sqlalchemy import func
    #
    # try:
    #     query = db.session.query(
    #         func.week(EnergyReading.timestamp).label('week'),
    #         func.sum(EnergyReading.consumption).label('total')
    #     ).filter(
    #         EnergyReading.timestamp >= datetime.now() - timedelta(weeks=weeks)
    #     )
    #
    #     if user_id:
    #         query = query.filter(EnergyReading.user_id == user_id)
    #
    #     results = query.group_by(func.week(EnergyReading.timestamp)).all()
    #
    #     return {
    #         'weeks': [f'Week {r.week}' for r in results],
    #         'consumption': [float(r.total or 0) for r in results]
    #     }
    # except Exception as e:
    #     print(f"Database error: {e}")
    #     return None
    pass


# ============================================================
# USAGE IN YOUR MAIN APP
# ============================================================

"""
In your main app.py or application initialization file:

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
db = SQLAlchemy(app)

# ... your other app configuration ...

# Register dashboard routes
from dashboard_backend import register_dashboard_routes
register_dashboard_routes(app)

# Now you can access:
# GET /api/dashboard-data - All data
# GET /api/dashboard-data/daily - Daily data only
# GET /api/dashboard-data/weekly - Weekly data only
# GET /api/dashboard-data/hourly - Hourly data only
# POST /api/dashboard-data/range - Custom date range
"""

# ============================================================
# CLIENT-SIDE JAVASCRIPT TO USE THESE ENDPOINTS
# ============================================================

"""
// In your JavaScript (browser)

// Option 1: Load all data at once
async function loadDashboard() {
    try {
        const response = await fetch('/api/dashboard-data');
        const data = await response.json();

        // Initialize dashboard manager
        const dashboard = new EnergyDashboardManager();
        dashboard.init(data);
    } catch (error) {
        console.error('Error loading dashboard:', error);
    }
}

// Option 2: Load specific view data
async function loadDailyView() {
    try {
        const response = await fetch('/api/dashboard-data/daily');
        const data = await response.json();
        dashboard.updateViewData('daily', data.daily);
    } catch (error) {
        console.error('Error loading daily view:', error);
    }
}

// Option 3: Load custom date range
async function loadCustomRange(startDate, endDate, view) {
    try {
        const response = await fetch('/api/dashboard-data/range', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                start_date: startDate,
                end_date: endDate,
                view: view
            })
        });
        const data = await response.json();
        dashboard.updateViewData(view, data[view]);
    } catch (error) {
        console.error('Error loading custom range:', error);
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', loadDashboard);
"""
