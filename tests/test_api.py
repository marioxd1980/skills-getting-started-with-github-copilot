import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.app import activities, app


class ActivityApiTests(unittest.TestCase):
    def setUp(self):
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
        activities_patch = patch.dict(activities, test_activities, clear=True)
        activities_patch.start()
        self.addCleanup(activities_patch.stop)
        self.client = TestClient(app)

    def test_root_redirects_to_frontend(self):
        response = self.client.get("/", follow_redirects=False)

        self.assertEqual(response.status_code, 307)
        self.assertEqual(response.headers["location"], "/static/index.html")

    def test_list_activities_returns_details_and_participants(self):
        response = self.client.get("/activities")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["Chess Club"],
            {
                "description": "Play chess",
                "schedule": "Fridays",
                "max_participants": 2,
                "participants": ["existing@example.com"],
            },
        )
        self.assertEqual(set(response.json()), {"Chess Club", "Full Club"})

    def test_signup_updates_activity_listing(self):
        response = self.client.post(
            "/activities/Chess%20Club/signup", params={"email": "new@example.com"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message"], "Signed up new@example.com for Chess Club")
        self.assertEqual(
            self.client.get("/activities").json()["Chess Club"]["participants"],
            ["existing@example.com", "new@example.com"],
        )

    def test_signup_unknown_activity_returns_not_found(self):
        response = self.client.post(
            "/activities/Unknown/signup", params={"email": "new@example.com"}
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Activity not found")

    def test_duplicate_signup_is_rejected(self):
        response = self.client.post(
            "/activities/Chess%20Club/signup", params={"email": "existing@example.com"}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Student is already signed up for this activity")
        self.assertEqual(activities["Chess Club"]["participants"], ["existing@example.com"])

    def test_signup_for_full_activity_is_rejected(self):
        response = self.client.post(
            "/activities/Full%20Club/signup", params={"email": "new@example.com"}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Activity is full")
        self.assertEqual(activities["Full Club"]["participants"], ["other@example.com"])

    def test_signup_and_unregister_require_email(self):
        for method in (self.client.post, self.client.delete):
            with self.subTest(method=method.__name__):
                response = method("/activities/Chess%20Club/signup")

                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["detail"][0]["loc"], ["query", "email"])
                self.assertEqual(activities["Chess Club"]["participants"], ["existing@example.com"])


if __name__ == "__main__":
    unittest.main()
