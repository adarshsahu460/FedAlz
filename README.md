# QuantumFed: Privacy-Preserving Federated Learning for Medical Imaging

## 🏥 System Overview

QuantumFed is a research-grade federated learning prototype that enables hospitals to collaborate on medical imaging analysis **without sharing raw patient data**. The system uses autoencoder-based feature extraction and PCA dimensionality reduction to ensure only privacy-preserving latent representations are transmitted.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          QUANTUMFED ARCHITECTURE                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                     HOSPITAL ZONE (LOCAL)                             │   │
│  │                                                                        │   │
│  │   ┌─────────┐    ┌──────────────┐    ┌──────────┐    ┌───────────┐   │   │
│  │   │   MRI   │───▶│ Preprocessing │───▶│TensorFlow│───▶│    PCA    │   │   │
│  │   │ Upload  │    │   Pipeline    │    │Autoencoder│   │  (m = 8)  │   │   │
│  │   └─────────┘    └──────────────┘    └──────────┘    └─────┬─────┘   │   │
│  │                                                              │         │   │
│  │   ⚠️ RAW MRI DATA NEVER LEAVES THIS ZONE                    │         │   │
│  └──────────────────────────────────────────────────────────────┼─────────┘   │
│                                                                  │             │
│                              HTTPS (8D Vector + Label Only)      ▼             │
│                                                                  │             │
│  ┌──────────────────────────────────────────────────────────────┼─────────┐   │
│  │                    FEDERATED SERVER ZONE                      │         │   │
│  │                                                               ▼         │   │
│  │   ┌─────────────┐    ┌──────────────┐    ┌──────────────────────┐     │   │
│  │   │   Hospital  │    │    Latent    │    │    Downstream        │     │   │
│  │   │Registration │    │   Vector DB  │    │    Classifier        │     │   │
│  │   │   & Auth    │    │  (8D only)   │    │    (Future)          │     │   │
│  │   └─────────────┘    └──────────────┘    └──────────────────────┘     │   │
│  │                                                                         │   │
│  │   ✅ NO RAW MRI DATA STORED OR PROCESSED HERE                          │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 🔐 Privacy Model

### Privacy Guarantees

1. **Raw Data Isolation**: MRI images are NEVER transmitted to the central server
2. **Local Processing**: All sensitive computation (preprocessing, autoencoder, PCA) happens at the hospital
3. **Information Bottleneck**: Only 8-dimensional latent vectors are shared
4. **Irreversibility**: PCA reduction + autoencoder compression makes reconstruction infeasible
5. **Authentication**: All API calls require valid JWT tokens

### Data Flow

```
Hospital Upload → Local Preprocessing → Autoencoder (latent=32) → PCA (dim=8) → Server
     ↓                    ↓                      ↓                     ↓           ↓
  [MRI Image]    [Normalized Tensor]    [32D Vector]           [8D Vector]   [Store]
  
⚠️ ONLY THE 8D VECTOR CROSSES THE NETWORK BOUNDARY
```

## 📁 Project Structure

```
QuantumFed/
├── README.md                       # This file
├── docker-compose.yml              # Container orchestration
├── requirements.txt                # Global dependencies
│
├── federated_server/               # Central server (Flask/FastAPI)
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI application
│   │   ├── config.py               # Server configuration
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── database.py         # SQLAlchemy models
│   │   │   └── schemas.py          # Pydantic schemas
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py             # Authentication endpoints
│   │   │   └── latent.py           # Latent vector endpoints
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py     # JWT handling
│   │   │   └── aggregation.py      # Latent aggregation
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── security.py         # Password hashing, etc.
│   ├── tests/
│   └── requirements.txt
│
├── hospital_service/               # Hospital-side processing
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI local service
│   │   ├── config.py               # Local configuration
│   │   ├── ml/
│   │   │   ├── __init__.py
│   │   │   ├── autoencoder.py      # TensorFlow autoencoder
│   │   │   ├── preprocessing.py    # MRI preprocessing
│   │   │   ├── pca_reducer.py      # PCA dimensionality reduction
│   │   │   └── pipeline.py         # End-to-end pipeline
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── upload.py           # MRI upload endpoints
│   │   │   └── status.py           # Processing status
│   │   └── services/
│   │       ├── __init__.py
│   │       └── federated_client.py # Communication with server
│   ├── models/                     # Saved TF models
│   ├── tests/
│   └── requirements.txt
│
└── frontend/                       # Web interface
    ├── static/
    │   ├── css/
    │   │   └── styles.css
    │   └── js/
    │       └── app.js
    ├── templates/
    │   ├── base.html
    │   ├── login.html
    │   ├── register.html
    │   ├── dashboard.html
    │   └── upload.html
    └── requirements.txt
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- TensorFlow 2.x
- PostgreSQL (or SQLite for development)

### Installation

```bash
# Clone the repository
cd QuantumFed

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running the Services

#### Terminal 1: Start Federated Server (Central)
```bash
cd federated_server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Terminal 2: Start Hospital Service (Local)
```bash
cd hospital_service
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

#### Access Points
- **Hospital Dashboard**: http://localhost:8001
- **Federated Server API**: http://localhost:8000/docs
- **Hospital Service API**: http://localhost:8001/docs

### Example Workflow

1. **Register your hospital** at http://localhost:8001/register
2. **Login** with your credentials
3. **Upload an MRI** (or use simulated data from dashboard)
4. **Watch the local processing pipeline**:
   - Preprocessing (normalization)
   - TensorFlow Autoencoder (32D latent)
   - PCA reduction (8D output)
5. **View results**: Only the 8D vector is shown/transmitted
6. **Train the SVM classifier** on collected vectors
7. **Run predictions** to classify CN vs EMCI

## 🧠 SVM Classifier

The federated server includes an SVM (Support Vector Machine) classifier for binary classification of patients as:
- **CN**: Cognitively Normal
- **EMCI**: Early Mild Cognitive Impairment

### How It Works

```
8D Latent Vectors → StandardScaler → RBF Kernel Feature Map → SVM Classifier → CN/EMCI
                         ↓                     ↓                     ↓
               Zero mean,          K(x,x') = exp(-γ||x-x'||²)     Decision
               Unit variance                                      Boundary
```

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/latent/train` | POST | Train SVM on all collected vectors |
| `/api/v1/latent/predict` | POST | Predict CN/EMCI for an 8D vector |
| `/api/v1/latent/model-info` | GET | Get model training status and stats |

### Example Usage

```python
# Train the classifier
import requests

response = requests.post(
    "http://localhost:8000/api/v1/latent/train",
    json={"min_samples": 10},
    headers={"Authorization": f"Bearer {token}"}
)
print(response.json())
# {"success": true, "message": "Classifier trained on 50 samples", 
#  "stats": {"accuracy": 0.85, "cv_mean": 0.82, ...}}

# Make a prediction
response = requests.post(
    "http://localhost:8000/api/v1/latent/predict",
    json={"latent_vector": [0.1, -0.2, 0.3, -0.1, 0.5, -0.4, 0.2, 0.1]},
    headers={"Authorization": f"Bearer {token}"}
)
print(response.json())
# {"prediction": "CN", "confidence": 0.87, 
#  "probabilities": {"CN": 0.87, "EMCI": 0.13}}
```

### Running with Docker (Optional)

```bash
# Build and start all services
docker-compose up --build

# Services will be available at:
# - http://localhost:8000 (Federated Server)
# - http://localhost:8001 (Hospital Service)
```

## 🔬 Technical Details

### Autoencoder Architecture

```
Input (128x128x1) → Conv2D(32) → Conv2D(64) → Conv2D(128) → Flatten → Dense(32) → Latent
Latent → Dense(128*16*16) → Reshape → ConvT(64) → ConvT(32) → ConvT(1) → Output (128x128x1)
```

- **Latent Dimension**: 32 (before PCA)
- **PCA Output**: 8 dimensions
- **Loss**: MSE + optional perceptual loss

### API Contracts

#### Hospital Registration
```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "hospital_name": "City Hospital",
  "email": "admin@cityhospital.org",
  "password": "secure_password",
  "location": "New York, USA"
}
```

#### Submit Latent Vector
```http
POST /api/v1/latent/submit
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json

{
  "hospital_id": "hosp_12345",
  "patient_id": "anonymous_hash",
  "latent_vector": [0.123, -0.456, 0.789, ...],  # 8 dimensions
  "label": "CN",  # CN or EMCI
  "metadata": {
    "scan_date": "2024-01-15",
    "modality": "T1-weighted"
  }
}
```

## 🧪 Simulated MRI Data

For development and testing, the system generates simulated MRI-like images:

```python
# Generates 128x128 grayscale images with brain-like structures
from hospital_service.app.ml.preprocessing import generate_simulated_mri

mri_batch = generate_simulated_mri(batch_size=32)
```

## 🔮 Future Extensions

- [ ] Quantum kernel integration for enhanced classification
- [ ] Differential privacy for additional guarantees
- [ ] Federated averaging (FedAvg) for model aggregation
- [ ] Real MRI dataset support (ADNI, OASIS)
- [ ] Secure multi-party computation

## 🏗️ Development

### Project Components

| Component | Port | Description |
|-----------|------|-------------|
| Federated Server | 8000 | Central server for hospital registration, latent vector storage |
| Hospital Service | 8001 | Local processing with autoencoder + PCA |
| Frontend | 8001 | Jinja2 templates served by hospital service |

### Key Files

- `hospital_service/app/ml/autoencoder.py` - TensorFlow CNN autoencoder
- `hospital_service/app/ml/pca_reducer.py` - scikit-learn PCA wrapper
- `hospital_service/app/ml/pipeline.py` - End-to-end processing pipeline
- `federated_server/app/services/aggregation.py` - Latent vector aggregation

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/
```

## 📄 License

This project is for research purposes only. See LICENSE for details.

## ⚠️ Disclaimer

This is a research prototype. Do not use with real patient data without proper IRB approval and HIPAA compliance measures.
