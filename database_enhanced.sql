-- =====================================================
-- SMART ENERGY PREDICTION SYSTEM - ENHANCED DATABASE
-- Complete database schema with all tables
-- =====================================================

-- Create database
CREATE DATABASE IF NOT EXISTS energy_prediction_system;
USE energy_prediction_system;

-- =====================================================
-- 1. USERS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('user', 'admin') DEFAULT 'user',
    profile_picture VARCHAR(255),
    phone_number VARCHAR(20),
    address TEXT,
    email_verified BOOLEAN DEFAULT FALSE,
    last_login TIMESTAMP NULL,

    -- User-entered date (shown on Profile page)
    member_since DATE NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_email (email),
    INDEX idx_username (username),
    INDEX idx_role (role),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 2. PREDICTIONS TABLE
-- =====================================================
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
    weather_condition VARCHAR(50),
    accuracy_score DECIMAL(5,4),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_user_date (user_id, created_at),
    INDEX idx_consumption (predicted_consumption),
    INDEX idx_hour (hour),
    INDEX idx_temperature (temperature),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 3. DEVICES TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS devices (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    device_name VARCHAR(100) NOT NULL,

    -- Prevent duplicates for the same user and device name
    UNIQUE KEY unique_user_device (user_id, device_name),
    device_type VARCHAR(50),
    brand VARCHAR(50),
    model VARCHAR(100),
    wattage INT,
    daily_usage_hours DECIMAL(5,2),
    location VARCHAR(100),
    status ENUM('active', 'inactive', 'maintenance') DEFAULT 'active',
    energy_efficiency_rating VARCHAR(5),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_user_status (user_id, status),
    INDEX idx_device_type (device_type),
    INDEX idx_energy_rating (energy_efficiency_rating)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================
-- 4. DEVICE_ENERGY_LOGS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS device_energy_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    device_id INT NOT NULL,
    energy_consumed DECIMAL(10,2),
    duration_minutes INT,
    cost DECIMAL(10,2),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,

    INDEX idx_device_timestamp (device_id, timestamp),
    INDEX idx_timestamp (timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- 5. SCHEDULES TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS schedules (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    device_id INT NOT NULL,
    start_time TIME,
    end_time TIME,
    days_of_week VARCHAR(50),
    repeat_type ENUM('daily', 'weekly', 'monthly', 'once') DEFAULT 'daily',
    is_active BOOLEAN DEFAULT TRUE,
    priority INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE,

    INDEX idx_user_active (user_id, is_active),
    INDEX idx_device (device_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- 6. ANOMALIES TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS anomalies (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    prediction_id INT,
    device_id INT,
    severity ENUM('low', 'medium', 'high', 'critical') DEFAULT 'medium',
    anomaly_type VARCHAR(50),
    message TEXT,
    detected_value DECIMAL(10,2),
    expected_value DECIMAL(10,2),
    is_resolved BOOLEAN DEFAULT FALSE,
    resolved_at TIMESTAMP NULL,

    -- Distinct user action states
    is_solved BOOLEAN DEFAULT FALSE,
    solved_at TIMESTAMP NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (prediction_id) REFERENCES predictions(id) ON DELETE SET NULL,
    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE SET NULL,

    INDEX idx_user_resolved (user_id, is_resolved),
    INDEX idx_severity (severity),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- 7. BUDGETS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS budgets (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    monthly_budget DECIMAL(10,2),
    monthly_limit DECIMAL(10,2),
    category VARCHAR(50) DEFAULT 'general',
    month_year VARCHAR(7) NOT NULL,
    alert_threshold DECIMAL(5,2) DEFAULT 80.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    UNIQUE KEY unique_user_month_category (user_id, month_year, category),
    INDEX idx_month (month_year)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- 8. NOTIFICATIONS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS notifications (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    title VARCHAR(200),
    message TEXT,
    type ENUM('info', 'warning', 'success', 'danger') DEFAULT 'info',
    is_read BOOLEAN DEFAULT FALSE,
    link VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_user_read (user_id, is_read),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- 9. ENERGY_TIPS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS energy_tips (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(200),
    description TEXT,
    category VARCHAR(50),
    estimated_savings DECIMAL(10,2),
    difficulty ENUM('easy', 'medium', 'hard') DEFAULT 'easy',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- 10. USER_FEEDBACK TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS user_feedback (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    rating INT CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    prediction_accuracy INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_rating (rating),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- 11. SYSTEM_LOGS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS system_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NULL,
    action VARCHAR(100),
    details TEXT,
    ip_address VARCHAR(45),
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_user (user_id),
    INDEX idx_action (action),
    INDEX idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- 12. REPORTS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS reports (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    report_type VARCHAR(50),
    report_format VARCHAR(10),
    file_path VARCHAR(255),
    date_range_start DATE,
    date_range_end DATE,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    INDEX idx_user_type (user_id, report_type),
    INDEX idx_generated (generated_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =====================================================
-- INSERT SAMPLE DATA
-- =====================================================

-- Insert sample energy tips
INSERT INTO energy_tips (title, description, category, estimated_savings, difficulty) VALUES
('Use LED Bulbs', 'Replace traditional bulbs with LED lights to reduce energy consumption by up to 75%', 'Lighting', 75.00, 'easy'),
('Unplug Idle Devices', 'Electronics continue to consume power even when turned off. Unplug them when not in use.', 'General', 50.00, 'easy'),
('Optimize AC Temperature', 'Set AC to 24°C for optimal cooling and energy efficiency', 'HVAC', 100.00, 'easy'),
('Use Natural Light', 'Maximize natural daylight to reduce artificial lighting needs', 'Lighting', 30.00, 'easy'),
('Regular Maintenance', 'Clean AC filters and refrigerator coils regularly for better efficiency', 'Appliances', 80.00, 'medium'),
('Smart Power Strips', 'Use smart power strips to automatically cut power to idle devices', 'Electronics', 60.00, 'medium'),
('Energy Star Appliances', 'Replace old appliances with Energy Star certified ones', 'Appliances', 200.00, 'hard'),
('Insulate Your Home', 'Proper insulation reduces heating and cooling costs significantly', 'HVAC', 300.00, 'hard');

-- Insert sample devices
INSERT INTO devices (user_id, device_name, device_type, wattage, daily_usage_hours, location, energy_efficiency_rating) VALUES
(1, 'Living Room AC', 'Air Conditioner', 1500, 8, 'Living Room', 'A+'),
(1, 'Refrigerator', 'Refrigerator', 200, 24, 'Kitchen', 'A++'),
(1, 'Washing Machine', 'Washing Machine', 500, 1, 'Laundry Room', 'A+'),
(1, 'Television', 'Entertainment', 100, 5, 'Living Room', 'A'),
(1, 'Desktop Computer', 'Computer', 300, 4, 'Office', 'B+');

-- =====================================================
-- STORED PROCEDURES
-- =====================================================

-- Procedure to get user energy summary
DELIMITER //
CREATE PROCEDURE GetUserEnergySummary(IN p_user_id INT)
BEGIN
    SELECT
        COUNT(*) as total_predictions,
        AVG(predicted_consumption) as avg_daily_consumption,
        SUM(estimated_cost) as total_cost,
        SUM(carbon_footprint) as total_carbon,
        MAX(predicted_consumption) as peak_consumption,
        MIN(predicted_consumption) as lowest_consumption
    FROM predictions
    WHERE user_id = p_user_id
    AND created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY);
END//
DELIMITER ;

-- Procedure to detect anomalies
DELIMITER //
CREATE PROCEDURE DetectAnomalies(IN p_user_id INT)
BEGIN
    SELECT
        p.*,
        AVG(p.predicted_consumption) OVER() as avg_consumption,
        STDDEV(p.predicted_consumption) OVER() as std_consumption
    FROM predictions p
    WHERE p.user_id = p_user_id
    AND ABS(p.predicted_consumption - AVG(p.predicted_consumption) OVER()) > 2 * STDDEV(p.predicted_consumption) OVER();
END//
DELIMITER ;

-- =====================================================
-- TRIGGERS
-- =====================================================

-- Trigger to log user actions
DELIMITER //
CREATE TRIGGER after_user_login
AFTER UPDATE ON users
FOR EACH ROW
BEGIN
    IF NEW.last_login IS NOT NULL AND OLD.last_login IS NULL THEN
        INSERT INTO system_logs (user_id, action, details)
        VALUES (NEW.id, 'login', 'User logged in successfully');
    END IF;
END//
DELIMITER ;

-- Trigger to auto-calculate cost and carbon
DELIMITER //
CREATE TRIGGER before_prediction_insert
BEFORE INSERT ON predictions
FOR EACH ROW
BEGIN
    IF NEW.estimated_cost IS NULL THEN
        SET NEW.estimated_cost = NEW.predicted_consumption * 0.12;
    END IF;

    IF NEW.carbon_footprint IS NULL THEN
        SET NEW.carbon_footprint = NEW.predicted_consumption * 0.233;
    END IF;
END//
DELIMITER ;

-- =====================================================
-- VIEWS
-- =====================================================

-- View for user dashboard
CREATE VIEW user_dashboard_view AS
SELECT
    u.id as user_id,
    u.username,
    COUNT(DISTINCT p.id) as prediction_count,
    COUNT(DISTINCT d.id) as device_count,
    AVG(p.predicted_consumption) as avg_consumption,
    SUM(p.estimated_cost) as total_cost,
    COUNT(DISTINCT a.id) as anomaly_count
FROM users u
LEFT JOIN predictions p ON u.id = p.user_id
LEFT JOIN devices d ON u.id = d.user_id
LEFT JOIN anomalies a ON u.id = a.user_id AND a.is_resolved = FALSE
GROUP BY u.id;

-- View for admin analytics
CREATE VIEW admin_analytics_view AS
SELECT
    DATE(p.created_at) as date,
    COUNT(p.id) as predictions,
    AVG(p.predicted_consumption) as avg_consumption,
    COUNT(DISTINCT p.user_id) as active_users,
    COUNT(a.id) as anomalies_detected
FROM predictions p
LEFT JOIN anomalies a ON p.id = a.prediction_id
GROUP BY DATE(p.created_at);

-- =====================================================
-- INDEXES FOR PERFORMANCE
-- =====================================================

CREATE INDEX idx_predictions_composite ON predictions(user_id, created_at, predicted_consumption);
CREATE INDEX idx_devices_composite ON devices(user_id, status, device_type);
CREATE INDEX idx_anomalies_composite ON anomalies(user_id, severity, is_resolved);
CREATE INDEX idx_notifications_composite ON notifications(user_id, is_read, created_at);

-- =====================================================
-- DATABASE MAINTENANCE
-- =====================================================

-- Event to clean old logs (runs daily)
DELIMITER //
CREATE EVENT IF NOT EXISTS clean_old_logs
ON SCHEDULE EVERY 1 DAY
DO
BEGIN
    DELETE FROM system_logs WHERE created_at < DATE_SUB(NOW(), INTERVAL 90 DAY);
    DELETE FROM notifications WHERE created_at < DATE_SUB(NOW(), INTERVAL 30 DAY) AND is_read = TRUE;
END//
DELIMITER ;

-- =====================================================
-- FINAL NOTES
-- =====================================================
-- Database version: 1.0
-- Last updated: 2024
-- Total tables: 12
-- Total stored procedures: 2
-- Total triggers: 2
-- Total views: 2
-- Total indexes: 12
-- =====================================================

SELECT 'Database setup completed successfully!' as status;
SELECT COUNT(*) as total_tables FROM information_schema.tables WHERE table_schema = 'energy_prediction_system';