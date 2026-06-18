-- EdgeGen Predict Database Schema

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'operator',
    created_at TIMESTAMP DEFAULT NOW(),
    last_login TIMESTAMP
);

-- Machines table
CREATE TABLE machines (
    id SERIAL PRIMARY KEY,
    machine_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(50) NOT NULL,
    location VARCHAR(100),
    status VARCHAR(20) DEFAULT 'healthy',  -- healthy, warning, critical, offline
    health_score FLOAT DEFAULT 100.0,
    installed_at TIMESTAMP DEFAULT NOW(),
    last_maintenance TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Sensor data table
CREATE TABLE sensor_data (
    id BIGSERIAL PRIMARY KEY,
    machine_id VARCHAR(50) REFERENCES machines(machine_id),
    temperature FLOAT,
    pressure FLOAT,
    rpm FLOAT,
    vibration FLOAT,
    power_consumption FLOAT,
    recorded_at TIMESTAMP DEFAULT NOW()
);

-- Predictions table
CREATE TABLE predictions (
    id SERIAL PRIMARY KEY,
    machine_id VARCHAR(50) REFERENCES machines(machine_id),
    failure_probability FLOAT,
    estimated_failure_hours INT,
    failure_type VARCHAR(100),
    confidence FLOAT,
    predicted_at TIMESTAMP DEFAULT NOW()
);

-- Alerts table
CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    machine_id VARCHAR(50) REFERENCES machines(machine_id),
    alert_type VARCHAR(50),  -- overheating, pressure_spike, vibration, rpm_fluctuation
    severity VARCHAR(20),    -- normal, warning, critical
    message TEXT,
    value FLOAT,
    threshold FLOAT,
    is_acknowledged BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Maintenance reports table
CREATE TABLE maintenance_reports (
    id SERIAL PRIMARY KEY,
    machine_id VARCHAR(50) REFERENCES machines(machine_id),
    generated_by INT REFERENCES users(id),
    risk_summary TEXT,
    root_cause TEXT,
    recommendations TEXT,
    anomalies_detected JSONB,
    report_data JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_sensor_machine_time ON sensor_data(machine_id, recorded_at DESC);
CREATE INDEX idx_alerts_machine ON alerts(machine_id, created_at DESC);
CREATE INDEX idx_predictions_machine ON predictions(machine_id, predicted_at DESC);

-- Seed default admin user (password: admin123)
INSERT INTO users (username, email, password_hash, role) VALUES
('admin', 'admin@edgegen.io', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMVEZEmm/0N1ILDWqLiHqfOeKi', 'admin'),
('operator', 'operator@edgegen.io', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMVEZEmm/0N1ILDWqLiHqfOeKi', 'operator');

-- Seed machines
INSERT INTO machines (machine_id, name, type, location, status, health_score) VALUES
('MCH-001', 'Compressor Alpha', 'Compressor', 'Plant A - Bay 1', 'healthy', 92.5),
('MCH-002', 'Pump Station Beta', 'Pump', 'Plant A - Bay 2', 'warning', 68.0),
('MCH-003', 'Turbine Gamma', 'Turbine', 'Plant B - Bay 1', 'critical', 34.2),
('MCH-004', 'Conveyor Delta', 'Conveyor', 'Plant B - Bay 3', 'healthy', 88.7),
('MCH-005', 'Hydraulic Press Epsilon', 'Press', 'Plant C - Bay 1', 'warning', 55.1),
('MCH-006', 'Cooling Tower Zeta', 'Cooling', 'Plant C - Bay 2', 'healthy', 95.3);
