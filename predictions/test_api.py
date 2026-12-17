import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from predictions import ml
from predictions.models import Prediction

CUSTOMER = {
    "tenure": 5, "MonthlyCharges": 80.5, "TotalCharges": 400.0, "SeniorCitizen": 0,
    "Contract": "Month-to-month", "InternetService": "Fiber optic",
    "PaymentMethod": "Electronic check", "PaperlessBilling": "Yes",
    "TechSupport": "No", "OnlineSecurity": "No",
}


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    monkeypatch.setattr(ml, "predict", lambda rows: [0.8] * len(rows))


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user("sara", password="pw12345!")


@pytest.fixture
def client(user):
    api = APIClient()
    api.force_authenticate(user)
    return api


@pytest.mark.django_db
def test_predict_requires_token():
    response = APIClient().post("/api/v1/predict/", CUSTOMER, format="json")
    assert response.status_code == 401


def test_health_is_public():
    assert APIClient().get("/api/v1/health/").status_code == 200


def test_predict_saves_a_row(client, user):
    response = client.post("/api/v1/predict/", CUSTOMER, format="json")
    assert response.status_code == 201
    assert response.data["will_churn"] is True
    assert user.predictions.count() == 1


def test_invalid_choice_returns_400(client):
    response = client.post("/api/v1/predict/", {**CUSTOMER, "Contract": "Weekly"}, format="json")
    assert response.status_code == 400
    assert "Contract" in response.data


def test_missing_field_returns_400(client):
    payload = {k: v for k, v in CUSTOMER.items() if k != "tenure"}
    assert client.post("/api/v1/predict/", payload, format="json").status_code == 400


def test_batch_predict(client, user):
    response = client.post("/api/v1/predict/batch/", {"customers": [CUSTOMER, CUSTOMER]}, format="json")
    assert response.status_code == 201
    assert len(response.data) == 2
    assert user.predictions.count() == 2


def test_history_shows_only_own_rows(client):
    other = get_user_model().objects.create_user("omar", password="pw12345!")
    Prediction.objects.create(
        user=other, features=CUSTOMER, churn_probability=0.1,
        will_churn=False, model_version="1.0.0",
    )
    client.post("/api/v1/predict/", CUSTOMER, format="json")
    response = client.get("/api/v1/predictions/")
    assert response.data["count"] == 1


def test_filter_by_will_churn(client):
    client.post("/api/v1/predict/", CUSTOMER, format="json")
    assert client.get("/api/v1/predictions/?will_churn=true").data["count"] == 1
    assert client.get("/api/v1/predictions/?will_churn=false").data["count"] == 0
