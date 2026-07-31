"""
Machine Learning Models for Smart Energy Prediction System
Includes: Prediction Models, Anomaly Detection, Optimization, Time Series Analysis
"""

import numpy as np

from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing import StandardScaler, MinMaxScaler, LabelEncoder
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, IsolationForest
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.neural_network import MLPRegressor
from sklearn.svm import SVR

from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import pickle
import joblib
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class EnergyPredictionModel:
    """Main energy prediction model using ensemble methods"""

    def __init__(self):
        self.models = {}
        self.scaler = StandardScaler()
        self.best_model = None
        self.model_performance = {}

    def create_models(self):
        """Create multiple ML models for comparison"""
        models = {
            'random_forest': RandomForestRegressor(
                n_estimators=20,
                max_depth=15,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            ),
            'gradient_boosting': GradientBoostingRegressor(
                n_estimators=20,
                learning_rate=0.1,
                max_depth=5,
                random_state=42
            ),
            'linear_regression': LinearRegression(),
            'ridge': Ridge(alpha=1.0),
            'lasso': Lasso(alpha=0.1),
            # 'svr': SVR(kernel='rbf', C=100, gamma='auto'),

            #'neural_network': MLPRegressor(
                #hidden_layer_sizes=(100, 50, 25),
                #activation='relu',
                #solver='adam',
                #max_iter=500,
                #random_state=42
            #),
        }
        return models

    def generate_training_data(self, n_samples=10000):
        """Generate synthetic training data with realistic patterns"""
        np.random.seed(42)

        # Features
        temperature = np.random.uniform(-10, 45, n_samples)
        humidity = np.random.uniform(20, 95, n_samples)
        hour = np.random.randint(0, 24, n_samples)
        day_of_week = np.random.randint(0, 7, n_samples)
        is_weekend = (day_of_week >= 5).astype(int)
        appliance_usage = np.random.randint(1, 10, n_samples)

        # Additional advanced features
        season = np.random.randint(0, 4, n_samples)  # 0:Winter, 1:Spring, 2:Summer, 3:Fall
        occupancy = np.random.randint(0, 5, n_samples)  # Number of people
        cloud_cover = np.random.uniform(0, 100, n_samples)
        wind_speed = np.random.uniform(0, 30, n_samples)

        # Complex energy consumption calculation
        base_load = 0.5

        # Temperature effect (more AC/heating in extreme temps)
        temp_effect = 0.08 * np.abs(temperature - 22) * ((temperature > 25) | (temperature < 18))

        # Humidity effect (more dehumidification in high humidity)
        humidity_effect = 0.03 * (humidity > 70) * (humidity - 70)

        # Daily pattern (peak in morning and evening)
        morning_peak = 0.3 * ((hour >= 6) & (hour <= 9)).astype(int)
        evening_peak = 0.4 * ((hour >= 18) & (hour <= 22)).astype(int)

        # Weekend vs weekday difference
        weekend_effect = 0.5 * is_weekend

        # Appliance usage
        appliance_effect = 0.35 * appliance_usage

        # Seasonal effect
        season_effect = np.where(season == 2, 0.3,  # Summer
                                np.where(season == 0, 0.2,  # Winter
                                        0.1))  # Spring/Fall

        # Occupancy effect
        occupancy_effect = 0.1 * occupancy

        # Weather effect
        weather_effect = 0.02 * cloud_cover - 0.01 * wind_speed

        # Total energy consumption
        energy = (base_load + temp_effect + humidity_effect + morning_peak +
                 evening_peak + weekend_effect + appliance_effect +
                 season_effect + occupancy_effect + weather_effect +
                 np.random.normal(0, 0.2, n_samples))

        # Ensure positive values
        energy = np.abs(energy) + 0.3

        # Create feature matrix
        X = np.column_stack([
            temperature, humidity, hour, day_of_week, is_weekend,
            appliance_usage, season, occupancy, cloud_cover, wind_speed
        ])

        feature_names = [
            'temperature', 'humidity', 'hour', 'day_of_week', 'is_weekend',
            'appliance_usage', 'season', 'occupancy', 'cloud_cover', 'wind_speed'
        ]

        return X, energy, feature_names

    def train_models(self, X_train, y_train):
        """Train multiple models and select the best"""
        models = self.create_models()

        print("="*60)
        print("Training Multiple ML Models...")
        print("="*60)

        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)

        for name, model in models.items():
            try:
                # Train model
                model.fit(X_train_scaled, y_train)

                # Cross-validation score
                cv_scores = cross_val_score(model, X_train_scaled, y_train,
                                           cv=5, scoring='r2')

                self.models[name] = model
                self.model_performance[name] = {
                    'cv_mean': cv_scores.mean(),
                    'cv_std': cv_scores.std(),
                    'model': model
                }

                print(f"✓ {name.replace('_', ' ').title()}: R² = {cv_scores.mean():.4f} (±{cv_scores.std():.4f})")

            except Exception as e:
                print(f"✗ {name}: Training failed - {str(e)}")

        # Select best model
        best_name = max(self.model_performance,
                       key=lambda x: self.model_performance[x]['cv_mean'])
        self.best_model = self.models[best_name]

        print(f"\n🏆 Best Model: {best_name.replace('_', ' ').title()}")
        print(f"   R² Score: {self.model_performance[best_name]['cv_mean']:.4f}")

        return self.best_model

    def hyperparameter_tuning(self, X_train, y_train):
        """Optimize hyperparameters for the best model"""
        print("\n" + "="*60)
        print("Hyperparameter Tuning...")
        print("="*60)

        param_grid = {
            'n_estimators': [50, 100, 200],
            'max_depth': [10, 15, 20, None],
            'min_samples_split': [2, 5, 10],
            'min_samples_leaf': [1, 2, 4]
        }

        rf = RandomForestRegressor(random_state=42, n_jobs=-1)
        grid_search = GridSearchCV(rf, param_grid, cv=5,
                                  scoring='r2', n_jobs=-1, verbose=1)
        grid_search.fit(X_train, y_train)

        print(f"Best Parameters: {grid_search.best_params_}")
        print(f"Best Score: {grid_search.best_score_:.4f}")

        return grid_search.best_estimator_

    def predict(self, features):
        """Make prediction using the best model"""
        if self.best_model is None:
            raise ValueError("Model not trained. Run train_models() first.")

        features_scaled = self.scaler.transform(features)
        prediction = self.best_model.predict(features_scaled)
        return prediction

    def save_models(self, filepath='models/'):
        """Save trained models to disk"""
        import os
        os.makedirs(filepath, exist_ok=True)

        joblib.dump(self.best_model, f'{filepath}/energy_model.pkl')
        joblib.dump(self.scaler, f'{filepath}/scaler.pkl')

        with open(f'{filepath}/model_performance.pkl', 'wb') as f:
            pickle.dump(self.model_performance, f)

        print(f"✅ Models saved to {filepath}")


class AnomalyDetectionModel:
    """Detect anomalies in energy consumption patterns"""

    def __init__(self):
        self.isolation_forest = None
        self.kmeans = None
        self.threshold = None

    def train_anomaly_detector(self, historical_data):
        """Train anomaly detection algorithms"""
        print("\n" + "="*60)
        print("Training Anomaly Detection Models...")
        print("="*60)

        # Isolation Forest
        self.isolation_forest = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_estimators=100
        )
        self.isolation_forest.fit(historical_data)

        # K-means for clustering-based anomaly detection
        self.kmeans = KMeans(n_clusters=5, random_state=42)
        clusters = self.kmeans.fit_predict(historical_data)

        # Calculate distance threshold
        distances = []
        for i, point in enumerate(historical_data):
            cluster_center = self.kmeans.cluster_centers_[clusters[i]]
            dist = np.linalg.norm(point - cluster_center)
            distances.append(dist)

        self.threshold = np.percentile(distances, 95)

        print(f"✓ Isolation Forest trained")
        print(f"✓ K-means clustering with {self.kmeans.n_clusters} clusters")
        print(f"✓ Anomaly threshold: {self.threshold:.4f}")

    def detect_anomaly(self, data_point):
        """Detect if a data point is anomalous"""
        if self.isolation_forest is None:
            raise ValueError("Anomaly detector not trained")

        # Isolation Forest prediction
        iforest_pred = self.isolation_forest.predict([data_point])[0]

        # K-means distance check
        cluster = self.kmeans.predict([data_point])[0]
        cluster_center = self.kmeans.cluster_centers_[cluster]
        distance = np.linalg.norm(data_point - cluster_center)

        # Combined anomaly score
        is_anomaly = (iforest_pred == -1) or (distance > self.threshold)

        # Calculate severity
        if is_anomaly:
            severity = self.calculate_severity(distance)
            return True, severity
        return False, 'normal'

    def calculate_severity(self, distance):
        """Calculate anomaly severity level"""
        ratio = distance / self.threshold
        if ratio > 2.0:
            return 'critical'
        elif ratio > 1.5:
            return 'high'
        elif ratio > 1.2:
            return 'medium'
        else:
            return 'low'

    def get_anomaly_pattern(self, anomaly_data):
        """Analyze pattern of detected anomalies"""
        patterns = {
            'peak_hours': False,
            'weekend_spike': False,
            'temperature_correlation': False,
            'time_based': False
        }

        # Analyze hour distribution
        hours = [d[2] for d in anomaly_data]  # Assuming hour is at index 2
        peak_hours = [h for h in hours if 18 <= h <= 22 or 6 <= h <= 9]
        if len(peak_hours) / len(anomaly_data) > 0.6:
            patterns['peak_hours'] = True

        return patterns


class ConsumptionOptimizer:
    """Optimize energy consumption using ML algorithms"""

    def __init__(self):
        self.optimization_model = None
        self.scaler = MinMaxScaler()

    def optimize_schedule(self, appliances, time_slots, constraints):
        """Find optimal appliance schedule using genetic algorithm concept"""

        # Convert to numpy arrays
        appliance_power = np.array([a['wattage'] for a in appliances])
        appliance_priority = np.array([a.get('priority', 1) for a in appliances])

        # Cost calculation function
        def calculate_cost(schedule):
            total_cost = 0
            for i, time in enumerate(schedule):
                # Peak hour rates
                if time in [7, 8, 9, 18, 19, 20]:  # Peak hours
                    rate = constraints.get('peak_rate', 0.15)
                elif time in [22, 23, 0, 1, 2, 3, 4, 5]:  # Off-peak
                    rate = constraints.get('off_peak_rate', 0.08)
                else:  # Normal hours
                    rate = constraints.get('normal_rate', 0.12)

                energy = appliance_power[i] * 1  # 1 hour usage
                cost = energy * rate / 1000  # Convert to kWh

                # Priority weighting
                cost = cost / appliance_priority[i]
                total_cost += cost

            return total_cost

        # Generate random initial schedule
        np.random.seed(42)
        population_size = 100
        population = []

        for _ in range(population_size):
            schedule = np.random.choice(time_slots, size=len(appliances))
            population.append(schedule)

        # Simple genetic algorithm optimization
        generations = 50
        for generation in range(generations):
            # Calculate fitness
            fitness = [-calculate_cost(s) for s in population]

            # Select top 20%
            selection = np.argsort(fitness)[-20:]
            new_population = [population[i] for i in selection]

            # Crossover
            while len(new_population) < population_size:
                parent1, parent2 = np.random.choice(len(new_population), 2, replace=False)
                crossover_point = np.random.randint(1, len(appliances))
                child = np.concatenate([new_population[parent1][:crossover_point],
                                       new_population[parent2][crossover_point:]])
                new_population.append(child)

            population = new_population

        # Best schedule
        best_schedule = min(population, key=calculate_cost)
        best_cost = calculate_cost(best_schedule)

        return {
            'schedule': best_schedule.tolist(),
            'estimated_cost': best_cost,
            'savings': (calculate_cost(np.random.choice(time_slots, size=len(appliances))) - best_cost)
        }

    def predict_savings(self, current_usage, optimized_usage):
        """Calculate potential savings"""
        savings = current_usage - optimized_usage
        savings_percentage = (savings / current_usage) * 100

        return {
            'absolute_savings': savings,
            'percentage_savings': savings_percentage,
            'monthly_savings': savings * 30,
            'yearly_savings': savings * 365
        }


class TimeSeriesForecaster:
    """Advanced time series forecasting for energy consumption"""

    def __init__(self):
        self.models = {}
        self.history = []

    def create_lstm_style_features(self, data, sequence_length=24):
        """Create sequences for time series prediction"""
        X, y = [], []
        for i in range(len(data) - sequence_length):
            X.append(data[i:i+sequence_length])
            y.append(data[i+sequence_length])
        return np.array(X), np.array(y)

    def forecast_energy(self, historical_data, forecast_hours=24):
        """Forecast energy consumption for next N hours"""

        # Exponential smoothing
        alpha = 0.3  # Smoothing factor
        smoothed = [historical_data[0]]
        for value in historical_data[1:]:
            smoothed.append(alpha * value + (1 - alpha) * smoothed[-1])

        # Simple trend extrapolation
        trend = (smoothed[-1] - smoothed[-24]) / 24 if len(smoothed) >= 24 else 0

        forecasts = []
        last_value = smoothed[-1]
        for i in range(forecast_hours):
            # Add daily pattern
            hour_of_day = (datetime.now().hour + i) % 24
            daily_pattern = 0.2 * np.sin(2 * np.pi * hour_of_day / 24)

            # Weekend effect
            is_weekend = (datetime.now() + timedelta(hours=i)).weekday() >= 5
            weekend_effect = 0.5 if is_weekend else 0

            # Make forecast
            forecast = last_value + trend + daily_pattern + weekend_effect
            forecasts.append(max(0, forecast))
            last_value = forecast

        return forecasts

    def calculate_confidence_intervals(self, forecast_values, confidence=0.95):
        """Calculate confidence intervals for forecasts"""
        std_dev = np.std(forecast_values) * 0.1  # Assume 10% variance
        z_score = 1.96 if confidence == 0.95 else 2.58

        lower_bound = forecast_values - (z_score * std_dev)
        upper_bound = forecast_values + (z_score * std_dev)

        return {
            'lower': lower_bound,
            'upper': upper_bound,
            'std_dev': std_dev
        }


class PeakDemandPredictor:
    """Predict peak demand periods using classification"""

    def __init__(self):
        self.classifier = RandomForestRegressor(n_estimators=50, random_state=42)
        self.scaler = StandardScaler()

    def predict_peak_hours(self, energy_data):
        """Predict which hours will be peak demand hours"""
        # Extract features
        hours = [d['hour'] for d in energy_data]
        consumption = [d['consumption'] for d in energy_data]

        # Simple threshold-based peak detection
        threshold = np.percentile(consumption, 85)
        peaks = [1 if c > threshold else 0 for c in consumption]

        peak_hours = {}
        for hour in set(hours):
            hour_peaks = [peaks[i] for i, h in enumerate(hours) if h == hour]
            peak_hours[hour] = sum(hour_peaks) / len(hour_peaks) if hour_peaks else 0

        return peak_hours

    def get_peak_avoidance_suggestions(self, peak_hours):
        """Generate suggestions to avoid peak usage"""
        suggestions = []

        for hour, probability in peak_hours.items():
            if probability > 0.6:
                if 7 <= hour <= 9:
                    suggestions.append(f"Shift morning activities from {hour}:00 to earlier or later hours")
                elif 18 <= hour <= 22:
                    suggestions.append(f"Reduce usage at {hour}:00 - use high-power appliances before 5 PM")
                elif 12 <= hour <= 14:
                    suggestions.append(f"Consider off-peak cooking at {hour}:00")

        return suggestions


class EnergyLoadBalancer:
    """Balance and optimize energy load across devices"""

    def __init__(self):
        self.device_profiles = {}

    def register_device(self, device_id, wattage, priority, usage_pattern):
        """Register device with profile"""
        self.device_profiles[device_id] = {
            'wattage': wattage,
            'priority': priority,
            'usage_pattern': usage_pattern,
            'daily_energy': 0
        }

    def distribute_load(self, total_capacity, devices_to_run):
        """Distribute available capacity across devices based on priority"""

        # Sort devices by priority
        sorted_devices = sorted(devices_to_run,
                               key=lambda x: x.get('priority', 1),
                               reverse=True)

        allocation = []
        remaining_capacity = total_capacity

        for device in sorted_devices:
            if device['wattage'] <= remaining_capacity:
                allocation.append({
                    'device_id': device['id'],
                    'allocated': device['wattage'],
                    'status': 'full'
                })
                remaining_capacity -= device['wattage']
            elif remaining_capacity > 0.5 * device['wattage']:
                allocation.append({
                    'device_id': device['id'],
                    'allocated': remaining_capacity,
                    'status': 'partial'
                })
                remaining_capacity = 0
            else:
                allocation.append({
                    'device_id': device['id'],
                    'allocated': 0,
                    'status': 'deferred'
                })

        return {
            'allocation': allocation,
            'utilization': ((total_capacity - remaining_capacity) / total_capacity) * 100
        }


class MainModelController:
    """Main controller for all ML models"""

    def __init__(self):
        self.prediction_model = EnergyPredictionModel()
        self.anomaly_detector = AnomalyDetectionModel()
        self.optimizer = ConsumptionOptimizer()
        self.forecaster = TimeSeriesForecaster()
        self.peak_predictor = PeakDemandPredictor()
        self.load_balancer = EnergyLoadBalancer()

        self.is_trained = False

    def train_all_models(self):
        """Train all ML models with synthetic data"""
        print("\n" + "="*60)
        print("🚀 TRAINING ALL ML MODELS")
        print("="*60)

        # Train prediction model
        X, y, feature_names = self.prediction_model.generate_training_data(10000)
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        print("\n1️⃣ Training Energy Prediction Model...")
        self.prediction_model.train_models(X_train, y_train)

        # Test prediction model
        y_pred = self.prediction_model.predict(X_test)
        mse = mean_squared_error(y_test, y_pred)
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)

        print(f"\n📊 Prediction Model Performance:")
        print(f"   • MSE: {mse:.4f}")
        print(f"   • MAE: {mae:.4f}")
        print(f"   • R² Score: {r2:.4f}")

        # Train anomaly detector
        print("\n2️⃣ Training Anomaly Detection Model...")
        self.anomaly_detector.train_anomaly_detector(X)

        # Save models
        print("\n3️⃣ Saving Models...")
        self.prediction_model.save_models()

        self.is_trained = True

        print("\n✅ All models trained successfully!")
        return self

    def predict_energy_consumption(self, features):
        """Make energy consumption prediction"""
        if not self.is_trained:
            raise ValueError("Models not trained. Run train_all_models() first.")
        return self.prediction_model.predict(features)

    def detect_anomaly(self, data_point):
        """Detect anomaly in energy data"""
        return self.anomaly_detector.detect_anomaly(data_point)

    def optimize_consumption(self, appliances, time_slots, constraints):
        """Get consumption optimization suggestions"""
        return self.optimizer.optimize_schedule(appliances, time_slots, constraints)

    def forecast_energy_usage(self, historical_data, hours=24):
        """Forecast future energy usage"""
        return self.forecaster.forecast_energy(historical_data, hours)


# Example usage and testing
if __name__ == "__main__":
    # Initialize main controller
    controller = MainModelController()

    # Train all models
    controller.train_all_models()

    # Test prediction
    print("\n" + "="*60)
    print("🔮 TESTING MODEL PREDICTIONS")
    print("="*60)

    # Sample test data: [temperature, humidity, hour, day_of_week, is_weekend, appliance_usage, season, occupancy, cloud_cover, wind_speed]
    test_features = np.array([[25, 65, 14, 2, 0, 5, 2, 3, 30, 10]])
    prediction = controller.predict_energy_consumption(test_features)
    print(f"\nTest Prediction: {prediction[0]:.2f} kWh")

    # Test anomaly detection
    test_point = np.array([25, 65, 14, 2, 0, 5, 2, 3, 30, 10])
    is_anomaly, severity = controller.detect_anomaly(test_point)
    print(f"Anomaly Detection: {'Yes' if is_anomaly else 'No'} (Severity: {severity})")

    # Test optimization
    appliances = [
        {'id': 'ac', 'wattage': 1500, 'priority': 3},
        {'id': 'heater', 'wattage': 2000, 'priority': 2},
        {'id': 'fridge', 'wattage': 200, 'priority': 5}
    ]
    time_slots = [6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]
    constraints = {'peak_rate': 0.15, 'off_peak_rate': 0.08, 'normal_rate': 0.12}

    optimization = controller.optimize_consumption(appliances, time_slots, constraints)
    print(f"\nOptimization Results:")
    print(f"  • Optimal Schedule: {optimization['schedule']}")
    print(f"  • Estimated Cost: ${optimization['estimated_cost']:.2f}")
    print(f"  • Estimated Savings: ${optimization['savings']:.2f}")

    # Test forecasting
    historical = [5.2, 5.1, 4.8, 4.9, 5.3, 6.1, 7.2, 8.1, 7.8, 7.2, 6.5, 5.8,
                  5.2, 4.9, 4.8, 5.1, 6.2, 7.5, 8.5, 8.2, 7.5, 6.8, 6.0, 5.5]
    forecast = controller.forecast_energy_usage(historical, 12)
    print(f"\n24-Hour Forecast: {[round(f, 2) for f in forecast[:12]]}")

    print("\n" + "="*60)
    print("🎯 ALL MODELS READY FOR DEPLOYMENT!")
    print(" 🩷 ALL MODELS READY FOR DEPLOYMENT!")

# Save trained model example (kept outside training logic)
import joblib
joblib.dump(controller.prediction_model.best_model, 'energy_model.pkl')
joblib.dump(controller.prediction_model.scaler, 'scaler.pkl')
print("✅ Model and Scaler saved successfully!")
print("="*60)
