import logging

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db.models import Count, OuterRef, Subquery
from django.shortcuts import get_object_or_404
from rest_framework import serializers, viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ml import pipeline

from .models import Customer, Prediction

audit = logging.getLogger("audit")
MAX_BULK = 1000


class CustomerSerializer(serializers.ModelSerializer):
    latest_prediction = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = "__all__"
        extra_kwargs = {f: {"validators": [MinValueValidator(0), MaxValueValidator(10_000_000)]}
                        for f in pipeline.NUMERIC}

    def get_latest_prediction(self, obj):
        p = obj.predictions.first()
        return p and {"id": p.id, "probability": p.probability, "risk": p.risk,
                      "model_version": p.model_version}


class CustomerViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    queryset = Customer.objects.all()

    def get_queryset(self):
        qs = super().get_queryset().prefetch_related("predictions")
        if self.request.query_params.get("sort") == "risk":
            latest = Prediction.objects.filter(customer=OuterRef("pk")).values("probability")[:1]
            qs = qs.annotate(p=Subquery(latest)).order_by("-p", "id")
        return qs

    def perform_destroy(self, obj):
        audit.info("user=%s deleted customer=%s", self.request.user, obj.pk)
        obj.delete()


def score(customers):
    rows = [{f: getattr(c, f) for f in pipeline.RAW} for c in customers]
    if not rows:
        return []
    return Prediction.objects.bulk_create(
        Prediction(customer=c, features=r, **res)
        for c, r, res in zip(customers, rows, pipeline.predict(rows)))


def as_dict(p):
    return {"id": p.id, "customer_id": p.customer_id, "probability": p.probability,
            "will_churn": p.will_churn, "risk": p.risk, "model_version": p.model_version}


@api_view(["POST"])
def predict_one(request):
    """{"customer_id": 1} scores and stores; raw features score without storing."""
    if "customer_id" in request.data:
        cid = serializers.IntegerField().run_validation(request.data["customer_id"])
        prediction = score([get_object_or_404(Customer, pk=cid)])[0]
        audit.info("user=%s scored customer=%s", request.user, cid)
        return Response(as_dict(prediction))
    s = CustomerSerializer(data={"name": "adhoc", **request.data})
    s.is_valid(raise_exception=True)
    return Response(pipeline.predict([s.validated_data])[0])


@api_view(["POST"])
def predict_bulk(request):
    ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False,
                                max_length=MAX_BULK).run_validation(request.data.get("customer_ids"))
    found = list(Customer.objects.filter(pk__in=ids))
    audit.info("user=%s bulk scored %d customers", request.user, len(found))
    return Response({"predictions": [as_dict(p) for p in score(found)],
                     "missing": sorted(set(ids) - {c.pk for c in found})})


@api_view(["GET"])
def explain(request, pk):
    p = get_object_or_404(Prediction, pk=pk)
    if p.model_version != pipeline.load()["meta"]["version"]:
        return Response({"detail": "Made by an older model. Predict again."}, status=409)
    return Response({**as_dict(p), **pipeline.explain(p.features)})


@api_view(["GET"])
def metrics(request):
    return Response(pipeline.load()["meta"])


@api_view(["GET"])
def dashboard(request):
    version = pipeline.load()["meta"]["version"]
    latest = Prediction.objects.filter(customer=OuterRef("pk"), model_version=version).values("risk")[:1]
    counts = Customer.objects.annotate(r=Subquery(latest)).values("r").annotate(n=Count("id")).order_by()
    risk = {row["r"] or "unscored": row["n"] for row in counts}
    return Response({"customers": Customer.objects.count(), "risk": risk,
                     "predictions_total": Prediction.objects.count(), "model_version": version})
