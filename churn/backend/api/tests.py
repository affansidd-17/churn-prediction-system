from django.contrib.auth.models import User
from rest_framework.test import APIClient, APITestCase

from ml import pipeline

ROW = {"name": "A", "tenure_months": 2, "monthly_charges": 1500, "total_charges": 3000,
       "support_tickets": 5, "usage_hours": 10, "late_payments": 3, "contract": "monthly",
       "payment_method": "cash", "internet_service": "fiber"}


class ApiTests(APITestCase):
    """Run after `manage.py train`."""

    def setUp(self):
        self.client.force_authenticate(User.objects.create_user("t", password="x"))

    def test_requires_auth(self):
        self.assertEqual(APIClient().get("/api/customers/").status_code, 401)

    def test_flow(self):
        cid = self.client.post("/api/customers/", ROW, format="json").data["id"]
        p = self.client.post("/api/predict/", {"customer_id": cid}, format="json").data
        self.assertTrue(p["will_churn"])
        e = self.client.get(f"/api/explain/{p['id']}/").data
        self.assertEqual(set(e["contributions"]), set(pipeline.RAW + pipeline.ENGINEERED))
        bulk = self.client.post("/api/predict/bulk/", {"customer_ids": [cid, 999]}, format="json").data
        self.assertEqual((len(bulk["predictions"]), bulk["missing"]), (1, [999]))
        self.assertEqual(self.client.get("/api/dashboard/").data["risk"], {"high": 1})
        self.assertEqual(self.client.get("/api/customers/?sort=risk").status_code, 200)
        self.assertIn("best_model", self.client.get("/api/model/metrics/").data)

    def test_validation(self):
        bad = {**ROW, "monthly_charges": -1, "contract": "weekly"}
        r = self.client.post("/api/predict/", bad, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.data), {"monthly_charges", "contract"})
        self.assertEqual(self.client.post("/api/predict/bulk/", {}, format="json").status_code, 400)
