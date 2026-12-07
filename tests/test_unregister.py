from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    test_activities = {
        "Chess Club": {
            "participants": ["student@example.com", "other@example.com", "student@example.com"]
        },
        "Art Club": {"participants": ["student@example.com"]},
    }
    with patch.dict(activities, test_activities, clear=True), TestClient(app) as client:
        yield client


def test_unregister_removes_all_entries_only_from_selected_activity(client):
    response = client.delete(
        "/activities/Chess%20Club/signup", params={"email": "student@example.com"}
    )

    assert response.status_code == 200
    assert activities["Chess Club"]["participants"] == ["other@example.com"]
    assert activities["Art Club"]["participants"] == ["student@example.com"]


def test_unknown_activity_returns_not_found(client):
    response = client.delete(
        "/activities/Unknown/signup", params={"email": "student@example.com"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregistered_student_returns_not_found(client):
    response = client.delete(
        "/activities/Chess%20Club/signup", params={"email": "missing@example.com"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"
    assert len(activities["Chess Club"]["participants"]) == 3
