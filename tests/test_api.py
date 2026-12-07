from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    test_activities = {
        "Chess Club": {
            "description": "Play chess",
            "schedule": "Fridays",
            "max_participants": 2,
            "participants": ["existing@example.com"],
        },
        "Full Club": {
            "description": "A full activity",
            "schedule": "Mondays",
            "max_participants": 1,
            "participants": ["other@example.com"],
        },
    }
    with patch.dict(activities, test_activities, clear=True), TestClient(app) as client:
        yield client


def test_root_redirects_to_frontend(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_list_activities_returns_details_and_participants(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()["Chess Club"] == {
        "description": "Play chess",
        "schedule": "Fridays",
        "max_participants": 2,
        "participants": ["existing@example.com"],
    }
    assert set(response.json()) == {"Chess Club", "Full Club"}


def test_signup_updates_activity_listing(client):
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "new@example.com"}
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Signed up new@example.com for Chess Club"
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com",
        "new@example.com",
    ]


def test_signup_unknown_activity_returns_not_found(client):
    response = client.post("/activities/Unknown/signup", params={"email": "new@example.com"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_duplicate_signup_is_rejected(client):
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "existing@example.com"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"
    assert activities["Chess Club"]["participants"] == ["existing@example.com"]


def test_signup_for_full_activity_is_rejected(client):
    response = client.post(
        "/activities/Full%20Club/signup", params={"email": "new@example.com"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Activity is full"
    assert activities["Full Club"]["participants"] == ["other@example.com"]


@pytest.mark.parametrize("method", ["post", "delete"])
def test_signup_and_unregister_require_email(client, method):
    response = getattr(client, method)("/activities/Chess%20Club/signup")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "email"]
    assert activities["Chess Club"]["participants"] == ["existing@example.com"]
