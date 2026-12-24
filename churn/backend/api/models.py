from django.db import models

from ml.pipeline import CATEGORIES


def choices(name):
    return [(v, v) for v in CATEGORIES[name]]


class Customer(models.Model):
    name = models.CharField(max_length=100)
    tenure_months = models.PositiveIntegerField()
    monthly_charges = models.FloatField()
    total_charges = models.FloatField()
    support_tickets = models.PositiveIntegerField()
    usage_hours = models.FloatField()
    late_payments = models.PositiveIntegerField()
    contract = models.CharField(max_length=20, choices=choices("contract"))
    payment_method = models.CharField(max_length=20, choices=choices("payment_method"))
    internet_service = models.CharField(max_length=20, choices=choices("internet_service"))
    churn = models.BooleanField(null=True, blank=True)  # known outcome, used for retraining

    class Meta:
        ordering = ["id"]


class ModelVersion(models.Model):
    version = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=40)
    metrics = models.JSONField()
    created = models.DateTimeField(auto_now_add=True)


class Prediction(models.Model):
    customer = models.ForeignKey(Customer, models.CASCADE, related_name="predictions")
    model_version = models.CharField(max_length=30)
    features = models.JSONField()  # snapshot, so explanations match the prediction
    probability = models.FloatField()
    will_churn = models.BooleanField()
    risk = models.CharField(max_length=10)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
