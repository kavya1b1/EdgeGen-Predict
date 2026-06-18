# ⚡ EdgeGen Predict
### Industrial AI Predictive Maintenance Copilot

Monitor machine sensor data, detect anomalies, predict failures, and get AI-powered maintenance recommendations — all in one dashboard.

---

## 🖼️ Features

| Feature | Description |
|---|---|
| **Dashboard** | Live summary of all machines — healthy, warning, critical |
| **Machine Monitoring** | Temperature, Pressure, RPM, Vibration, Health Score per machine |
| **Anomaly Detection** | Overheating, pressure spikes, vibration, RPM fluctuations |
| **Predictive Maintenance** | XGBoost ML model predicts failure probability & estimated failure window |
| **Groq AI Copilot** | Risk summary, root cause analysis, maintenance recommendations |
| **Analytics** | Chart.js dashboards — health trends, failure trends, alert trends |
| **Alerts** | Real-time critical/warning/normal alerts with acknowledgement |
| **PDF Reports** | Downloadable AI-generated maintenance reports |
| **Edge Simulator** | Python simulator that generates realistic sensor readings |

---

## 🛠️ Stack

- **Backend**: Python · FastAPI · SQLAlchemy
- **Database**: PostgreSQL
- **ML**: Scikit-Learn · XGBoost
- **AI**: Groq API (LLaMA-3 70B)
- **Frontend**: HTML · Bootstrap 5 · Chart.js · Vanilla JS
- **Deployment**: Docker · Docker Compose · Nginx

---

## 🚀 Quick Start (Docker — Recommended)

### 1. Clone the repo
```bash
git clone https://github.com/your-org/edgegen-predict.git
cd edgegen-predict
```

### 2. Configure environment
```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
nano .env
```

### 3. Start all services
```bash
docker-compose up --build
```

This starts:
- **PostgreSQL** on port `5432`
- **FastAPI backend** on port `8000`
- **Frontend (Nginx)** on port `3000`

### 4. Seed sample data (optional but recommended)
```bash
docker exec edgegen_backend python /app/../scripts/seed_data.py
```

### 5. Open the app
Navigate to **http://localhost:3000**

Login with:
- Username: `admin`
- Password: `admin123`

---

## 🔧 Local Development (Without Docker)

### Prerequisites
- Python 3.11+
- PostgreSQL 14+
- Node.js (optional, for live reload)

### Backend setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure database
cp ../.env.example ../.env
# Edit .env with your local DB URL

# Create DB
createdb edgegen_predict
psql edgegen_predict < ../schema.sql

# Start backend
uvicorn main:app --reload --port 8000
```

### Frontend setup
Serve the frontend folder with any static file server:
```bash
cd frontend
python -m http.server 3000
# or: npx serve . -p 3000
```

Then open **http://localhost:3000/login.html**

> **Note**: When running locally (not Docker), update `API` in `frontend/static/js/common.js` from `''` to `'http://localhost:8000'`

---

## 🤖 Edge Simulator

The edge simulator generates realistic sensor readings and pushes them to the API.

```bash
# Basic usage
python edge_simulator.py

# Custom options
python edge_simulator.py --url http://localhost:8000 --interval 3 --cycles 50

# Run as Docker service
docker-compose --profile simulator up
```

Options:
| Flag | Default | Description |
|---|---|---|
| `--url` | `http://localhost:8000` | Backend API URL |
| `--interval` | `3.0` | Seconds between readings |
| `--cycles` | `0` (infinite) | Number of cycles to run |
| `--username` | `admin` | Auth username |
| `--password` | `admin123` | Auth password |

---

## 🔑 Groq AI Setup

1. Get a free API key at https://console.groq.com
2. Add it to `.env`:
   ```
   GROQ_API_KEY=your-key-here
   ```
3. Restart the backend

> **Without a Gemini key**: The system still works — reports fall back to a rule-based analysis engine.

---

## 📁 Project Structure

```
edgegen-predict/
├── backend/
│   ├── main.py                 # FastAPI app entrypoint
│   ├── database.py             # SQLAlchemy models
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── routes/
│   │   ├── auth.py             # Login / register
│   │   ├── machines.py         # Machine CRUD + monitoring
│   │   ├── sensors.py          # Sensor ingestion + anomaly detection
│   │   ├── predictions.py      # ML failure predictions
│   │   ├── alerts.py           # Alert management
│   │   ├── reports.py          # Groq AI reports + PDF export
│   │   └── analytics.py        # Chart.js data endpoints
│   ├── ml/
│   │   └── model.py            # XGBoost training + inference
│   └── utils/
│       ├── auth.py             # JWT + bcrypt
│       ├── anomaly.py          # Threshold-based anomaly detection
│       └── gemini.py           # Gemini API integration
├── frontend/
│   ├── login.html
│   ├── dashboard.html
│   ├── machines.html
│   ├── analytics.html
│   ├── alerts.html
│   ├── reports.html
│   ├── nginx.conf
│   ├── Dockerfile
│   └── static/
│       ├── css/style.css
│       └── js/
│           ├── common.js
│           ├── dashboard.js
│           ├── machines.js
│           ├── analytics.js
│           ├── alerts.js
│           └── reports.js
├── scripts/
│   └── seed_data.py            # Historical data seeder
├── data/
│   └── sample_sensor_data.csv
├── docker/
│   └── Dockerfile.simulator
├── edge_simulator.py
├── schema.sql
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🔌 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/login` | Login, returns JWT |
| `GET` | `/api/machines/` | List all machines |
| `GET` | `/api/machines/summary` | Dashboard counts |
| `POST` | `/api/sensors/ingest` | Ingest sensor reading |
| `GET` | `/api/sensors/{id}/history` | Sensor history |
| `GET` | `/api/predictions/` | Latest prediction per machine |
| `GET` | `/api/alerts/` | List alerts (filterable) |
| `PUT` | `/api/alerts/{id}/acknowledge` | Acknowledge alert |
| `POST` | `/api/reports/{id}/generate` | Generate Groq AI report |
| `GET` | `/api/reports/{id}/pdf/{rid}` | Download PDF report |
| `GET` | `/api/analytics/overview` | Dashboard KPIs |
| `GET` | `/api/analytics/health-trends` | Chart data |
| `GET` | `/api/analytics/failure-trends` | Chart data |
| `GET` | `/api/analytics/alert-trends` | Chart data |

Full interactive docs at **http://localhost:8000/docs**

---

## 🧠 Machine Learning

The XGBoost model is trained on synthetic data at startup if no pre-trained model is found.

**Features used:**
- Temperature, Pressure, RPM, Vibration, Power Consumption, Runtime Hours

**Outputs:**
- Failure Probability (0–1)
- Estimated Time to Failure (hours)
- Predicted Failure Type

**Retrain manually:**
```bash
cd backend
python -c "from ml.model import train_models; train_models()"
```

---

## 👥 Default Users

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `operator` | `admin123` | operator |

---

## 📄 License

MIT — free to use, modify, and deploy.
