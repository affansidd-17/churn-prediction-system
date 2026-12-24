import os

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from api.models import Customer
from api.views import score
from ml import pipeline


class Command(BaseCommand):
    help = "Create the admin user and, if SEED_DEMO=1, demo customers."

    def handle(self, *args, **kw):
        name, password = os.getenv("ADMIN_USER"), os.getenv("ADMIN_PASSWORD")
        if name and password and not User.objects.filter(username=name).exists():
            User.objects.create_user(name, password=password)
        if os.getenv("SEED_DEMO") == "1" and not Customer.objects.exists():
            rows = pipeline.sample_data(200, seed=7).drop(columns="churn").to_dict("records")
            Customer.objects.bulk_create(Customer(name=f"Customer {i:03}", **r) for i, r in enumerate(rows, 1))
        score(list(Customer.objects.exclude(
            predictions__model_version=pipeline.load()["meta"]["version"])))
