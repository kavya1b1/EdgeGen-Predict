import numpy as np
import pandas as pd
from xgboost import XGBClassifier, XGBRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import pickle
import os

MODEL_PATH = os.path.join(os.path.dirname(__file__), "trained_model.pkl")


def generate_training_data(n_samples: int = 5000):
    """Generate synthetic training data for the failure prediction model."""
    np.random.seed(42)

    # Normal operating ranges
    temperature = np.random.normal(65, 10, n_samples)
    pressure = np.random.normal(90, 15, n_samples)
    rpm = np.random.normal(2500, 200, n_samples)
    vibration = np.random.normal(2.5, 0.8, n_samples)
    power = np.random.normal(50, 8, n_samples)
    runtime_hours = np.random.uniform(100, 8760, n_samples)

    # Compute failure probability based on sensor combination
    failure_score = (
        np.clip((temperature - 70) / 30, 0, 1) * 0.3 +
        np.clip((pressure - 110) / 50, 0, 1) * 0.25 +
        np.clip((vibration - 4.0) / 4.0, 0, 1) * 0.3 +
        np.clip((rpm - 3000) / 600, 0, 1) * 0.15
    )

    # Add runtime degradation
    failure_score += np.clip(runtime_hours / 10000, 0, 0.2)

    # Binary failure label
    failure = (failure_score + np.random.normal(0, 0.05, n_samples) > 0.5).astype(int)

    # Time to failure (hours) - only relevant for at-risk machines
    time_to_failure = np.where(
        failure == 1,
        np.clip(200 * (1 - failure_score) + np.random.normal(0, 20, n_samples), 1, 720),
        np.random.uniform(500, 2000, n_samples)
    )

    df = pd.DataFrame({
        "temperature": temperature,
        "pressure": pressure,
        "rpm": rpm,
        "vibration": vibration,
        "power_consumption": power,
        "runtime_hours": runtime_hours,
        "failure": failure,
        "time_to_failure": time_to_failure
    })

    return df


def train_models():
    """Train XGBoost models for failure classification and time-to-failure regression."""
    print("Generating training data...")
    df = generate_training_data(5000)

    features = ["temperature", "pressure", "rpm", "vibration", "power_consumption", "runtime_hours"]
    X = df[features].values
    y_class = df["failure"].values
    y_reg = df["time_to_failure"].values

    X_train, X_test, y_train_c, y_test_c, y_train_r, y_test_r = train_test_split(
        X, y_class, y_reg, test_size=0.2, random_state=42
    )

    # Scaler
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    # Failure classifier
    print("Training failure classifier...")
    classifier = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=42
    )
    classifier.fit(X_train_s, y_train_c, eval_set=[(X_test_s, y_test_c)], verbose=False)

    # Time-to-failure regressor
    print("Training time-to-failure regressor...")
    regressor = XGBRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        random_state=42
    )
    regressor.fit(X_train_s, y_train_r, eval_set=[(X_test_s, y_test_r)], verbose=False)

    model_bundle = {
        "classifier": classifier,
        "regressor": regressor,
        "scaler": scaler,
        "features": features
    }

    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model_bundle, f)

    acc = (classifier.predict(X_test_s) == y_test_c).mean()
    print(f"Model trained. Classifier accuracy: {acc:.3f}")
    return model_bundle


def load_models():
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            return pickle.load(f)
    return train_models()


# Load models at module import
_models = None

def get_models():
    global _models
    if _models is None:
        _models = load_models()
    return _models


def predict_failure(sensor_reading: dict, runtime_hours: float = 1000.0) -> dict:
    """Predict failure probability and estimated time to failure."""
    models = get_models()
    scaler = models["scaler"]
    classifier = models["classifier"]
    regressor = models["regressor"]
    features = models["features"]

    X = np.array([[
        sensor_reading.get("temperature", 65),
        sensor_reading.get("pressure", 90),
        sensor_reading.get("rpm", 2500),
        sensor_reading.get("vibration", 2.5),
        sensor_reading.get("power_consumption", 50),
        runtime_hours
    ]])

    X_scaled = scaler.transform(X)
    prob = float(classifier.predict_proba(X_scaled)[0][1])
    ttf = max(1, int(regressor.predict(X_scaled)[0]))

    # Determine failure type based on dominant anomaly
    temp = sensor_reading.get("temperature", 65)
    vib = sensor_reading.get("vibration", 2.5)
    pres = sensor_reading.get("pressure", 90)
    rpm = sensor_reading.get("rpm", 2500)

    scores = {
        "Bearing Failure": vib,
        "Overheating": temp / 100,
        "Pressure System Failure": pres / 150,
        "RPM Instability": rpm / 3600,
    }
    failure_type = max(scores, key=scores.get)

    return {
        "failure_probability": round(prob, 4),
        "estimated_failure_hours": ttf,
        "failure_type": failure_type,
        "confidence": round(0.75 + prob * 0.20, 4)
    }


if __name__ == "__main__":
    train_models()
    print("Model training complete.")
