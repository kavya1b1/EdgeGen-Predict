from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, BigInteger, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://edgegen:edgegen123@localhost:5432/edgegen_predict")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="operator")
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)


class Machine(Base):
    __tablename__ = "machines"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    type = Column(String(50), nullable=False)
    location = Column(String(100))
    status = Column(String(20), default="healthy")
    health_score = Column(Float, default=100.0)
    installed_at = Column(DateTime, default=datetime.utcnow)
    last_maintenance = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    sensor_data = relationship("SensorData", back_populates="machine", foreign_keys="SensorData.machine_id")
    predictions = relationship("Prediction", back_populates="machine", foreign_keys="Prediction.machine_id")
    alerts = relationship("Alert", back_populates="machine", foreign_keys="Alert.machine_id")


class SensorData(Base):
    __tablename__ = "sensor_data"
    id = Column(BigInteger, primary_key=True, index=True)
    machine_id = Column(String(50), ForeignKey("machines.machine_id"))
    temperature = Column(Float)
    pressure = Column(Float)
    rpm = Column(Float)
    vibration = Column(Float)
    power_consumption = Column(Float)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    machine = relationship("Machine", back_populates="sensor_data", foreign_keys=[machine_id])


class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), ForeignKey("machines.machine_id"))
    failure_probability = Column(Float)
    estimated_failure_hours = Column(Integer)
    failure_type = Column(String(100))
    confidence = Column(Float)
    predicted_at = Column(DateTime, default=datetime.utcnow)

    machine = relationship("Machine", back_populates="predictions", foreign_keys=[machine_id])


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), ForeignKey("machines.machine_id"))
    alert_type = Column(String(50))
    severity = Column(String(20))
    message = Column(Text)
    value = Column(Float)
    threshold = Column(Float)
    is_acknowledged = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    machine = relationship("Machine", back_populates="alerts", foreign_keys=[machine_id])


class MaintenanceReport(Base):
    __tablename__ = "maintenance_reports"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(String(50), ForeignKey("machines.machine_id"))
    generated_by = Column(Integer, ForeignKey("users.id"))
    risk_summary = Column(Text)
    root_cause = Column(Text)
    recommendations = Column(Text)
    anomalies_detected = Column(JSONB)
    report_data = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)
