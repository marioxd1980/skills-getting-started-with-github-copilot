import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregisterTests(unittest.TestCase):
    def setUp(self):
        self.activities = {
            "Chess Club": {"participants": ["student@example.com", "other@example.com", "student@example.com"]},
            "Art Club": {"participants": ["student@example.com"]},
        }
        self.patch = patch.dict(activities, self.activities, clear=True)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.client = TestClient(app)

    def test_unregister_removes_all_entries_only_from_selected_activity(self):
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "student@example.com"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(activities["Chess Club"]["participants"], ["other@example.com"])
        self.assertEqual(activities["Art Club"]["participants"], ["student@example.com"])

    def test_unknown_activity_returns_not_found(self):
        response = self.client.delete(
            "/activities/Unknown/signup", params={"email": "student@example.com"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Activity not found")

    def test_unregistered_student_returns_not_found(self):
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": "missing@example.com"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Student is not signed up for this activity")
        self.assertEqual(len(activities["Chess Club"]["participants"]), 3)


if __name__ == "__main__":
    unittest.main()
