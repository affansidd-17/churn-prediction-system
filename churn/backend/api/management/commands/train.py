import pandas as pd
from django.core.management.base import BaseCommand

from api.models import Customer, ModelVersion
from ml import pipeline


class Command(BaseCommand):
    help = "Train models from sample data (default), --csv FILE, or --from-db."

    def add_arguments(self, parser):
        source = parser.add_mutually_exclusive_group()
        source.add_argument("--csv")
        source.add_argument("--from-db", action="store_true")
        parser.add_argument("--if-missing", action="store_true")

    def handle(self, *args, csv, from_db, if_missing, **kw):
        if if_missing and (pipeline.ARTIFACTS / "model.joblib").exists():
            meta = pipeline.load()["meta"]
        else:
            if csv:
                data = pd.read_csv(csv)
            elif from_db:
                data = pd.DataFrame(Customer.objects.exclude(churn=None).values(*pipeline.RAW, "churn"))
            else:
                data = pipeline.sample_data()
            meta = pipeline.train(data)
        ModelVersion.objects.get_or_create(
            version=meta["version"], defaults={"name": meta["best_model"], "metrics": meta["models"]})
        for name, r in meta["models"].items():
            t = r["test"]
            self.stdout.write(f"{name:20} val_cost={r['cost']} test_auc={t['roc_auc']:.3f} "
                              f"recall={t['recall']:.3f} precision={t['precision']:.3f} f1={t['f1']:.3f}")
        self.stdout.write(f"selected: {meta['best_model']} threshold={meta['threshold']}")
