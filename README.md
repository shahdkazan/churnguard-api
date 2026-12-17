# ChurnGuard API

A customer churn prediction REST API built with Django REST Framework and an XGBoost machine learning pipeline, featuring token authentication, batch predictions, prediction history, PostgreSQL, and Docker.

[![CI](https://github.com/shahdkazan/churnguard-api/actions/workflows/ci.yml/badge.svg)](https://github.com/shahdkazan/churnguard-api/actions/workflows/ci.yml)

## Architecture

The following diagram illustrates how clients interact with the API, how predictions are generated, and how results are persisted.

```mermaid
flowchart LR
    Client -->|Token auth| API[Django + DRF]
    API --> Model[scikit-learn pipeline]
    API --> DB[(PostgreSQL)]
```

## Quickstart

### Prerequisites

- Docker
- Docker Compose

### 1. Clone the repository

```bash
git clone https://github.com/shahdkazan/churnguard-api.git
cd churnguard-api
```

### 2. Build and start the services

```bash
docker compose up --build
```

The API will be available at `http://localhost:8000/`.

### 3. Create a superuser

Open another terminal and run:

```bash
docker compose exec web python manage.py createsuperuser
```

Follow the prompts to create your account.

### 4. Obtain an authentication token

```powershell
curl.exe -X POST http://localhost:8000/api/v1/auth/token/ -d "username=YOUR_USERNAME" -d "password=YOUR_PASSWORD"
```

The response contains your authentication token:

```json
{
  "token": "YOUR_AUTH_TOKEN"
}
```

### 5. Make a prediction

Replace `YOUR_AUTH_TOKEN` with the token obtained in the previous step.

```powershell
$headers = @{
    Authorization = "Token YOUR_AUTH_TOKEN"
}

$body = @{
    tenure = 5
    MonthlyCharges = 80.5
    TotalCharges = 400
    SeniorCitizen = 0
    Contract = "Month-to-month"
    InternetService = "Fiber optic"
    PaymentMethod = "Electronic check"
    PaperlessBilling = "Yes"
    TechSupport = "No"
    OnlineSecurity = "No"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/v1/predict/" `
    -Method Post `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $body
```

The API returns the prediction record, including the churn probability, decision, model version, and submitted features. The probability depends on the supplied customer data.

## API Endpoints

All endpoints except the health check and authentication endpoint require token authentication.

Base URL: `/api/v1/`

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| GET | `/api/v1/health/` | Check API health and model version | Public |
| POST | `/api/v1/auth/token/` | Obtain an authentication token | Public |
| POST | `/api/v1/predict/` | Generate and save a single prediction | Required |
| POST | `/api/v1/predict/batch/` | Generate and save multiple predictions | Required |
| GET | `/api/v1/predictions/` | Retrieve the authenticated user's prediction history | Required |
| GET | `/api/v1/predictions/{id}/` | Retrieve a specific prediction | Required |

### Additional Features

- Filter prediction history by churn status, probability range, and creation date.
- Paginated prediction history.
- Input validation with descriptive error responses.
- Interactive API documentation through Swagger UI.
- Django administration interface for managing prediction records.

**API Documentation:** `http://localhost:8000/api/docs/`

**Admin Dashboard:** `http://localhost:8000/admin/`

## Machine Learning Model

ChurnGuard uses an XGBoost classification pipeline to estimate the probability that a telecommunications customer will churn.

### Model Details

| Property | Value |
|---|---|
| Dataset | IBM Telco Customer Churn |
| Algorithm | XGBClassifier |
| Preprocessing | ColumnTransformer + OneHotEncoder |
| Framework | scikit-learn + XGBoost |
| Evaluation | Stratified 80/20 train-test split |
| Random State | 42 |
| Held-out ROC-AUC | **0.822** |
| Decision Threshold | 0.5 |

### Input Features

The model uses 10 customer attributes:

**Numerical features**
- `tenure`: Number of months the customer has stayed.
- `MonthlyCharges`: Customer's monthly charges.
- `TotalCharges`: Total charges accumulated.
- `SeniorCitizen`: Whether the customer is a senior citizen (0 or 1).

**Categorical features**
- `Contract`: Contract type.
- `InternetService`: Internet service type.
- `PaymentMethod`: Payment method.
- `PaperlessBilling`: Paperless billing preference.
- `TechSupport`: Technical support subscription.
- `OnlineSecurity`: Online security subscription.

### Prediction Logic

The model outputs a churn probability between 0 and 1.

A decision threshold of 0.5 determines the final prediction:

- Probability ≥ 0.5: Likely to churn (`will_churn = true`).
- Probability < 0.5: Unlikely to churn (`will_churn = false`).

The preprocessing steps and trained estimator are stored together in a single serialized pipeline (`artifacts/churn_model.joblib`), ensuring consistent transformations between training and inference.

## Design Decisions

### 1. Token-Based Authentication

Django REST Framework's TokenAuthentication provides a lightweight authentication mechanism for API clients.

It allows clients to authenticate API requests using a token. Protected endpoints ensure users can only access their own prediction records.

### 2. Lazy Model Loading and Caching

The trained machine learning pipeline is loaded on first use rather than during every API request.

Using Python's `lru_cache(maxsize=1)` keeps the model in memory after its initial load. This avoids repeated disk I/O and reduces prediction request overhead.

### 3. Atomic Database Transactions

Batch predictions use Django's `transaction.atomic` to ensure database consistency.

All prediction records are saved within a single transaction. If an error occurs during the operation, the transaction rolls back instead of leaving partially saved batch results.

### 4. JSONField for Customer Features

Customer input features are stored in a Django JSONField rather than separate database columns.

This preserves the original prediction input alongside its output, making individual predictions easier to inspect and audit without requiring a rigid database schema for every feature.

## Running Tests

The project uses **pytest** and **pytest-django** to test API functionality.

The test suite uses a mocked prediction function, allowing API tests to run independently of the actual trained model.

### Run locally

Activate your virtual environment and execute:

```bash
pytest -q
```

### Run with Docker

```bash
docker compose exec web pytest -q
```

### Test Coverage

The test suite verifies:

- Authentication requirements for protected endpoints.
- Public health-check accessibility.
- Successful prediction creation and database persistence.
- Input validation and invalid categorical values.
- Missing required fields.
- Batch prediction functionality.
- User-specific prediction history isolation.
- Filtering prediction history by churn status.

## API Documentation Screenshot

Swagger UI provides interactive documentation for exploring endpoints, request schemas, authentication requirements, and response formats.

Access it locally at `http://localhost:8000/api/docs/`.

![ChurnGuard API Swagger UI](docs/api-docs.png)

*To display the screenshot, save your captured Swagger UI image as `api-docs.png` inside the repository's `docs/` directory.*
