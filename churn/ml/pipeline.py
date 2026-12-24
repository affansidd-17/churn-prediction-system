"""Data -> features -> 3 models -> selection -> threshold -> saved artifact -> SHAP."""
import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

ARTIFACTS = Path(__file__).parent / "artifacts"
NUMERIC = ["tenure_months", "monthly_charges", "total_charges", "support_tickets",
           "usage_hours", "late_payments"]
CATEGORIES = {
    "contract": ["monthly", "yearly", "two_year"],
    "payment_method": ["card", "bank_transfer", "upi", "cash"],
    "internet_service": ["fiber", "dsl", "none"],
}
RAW = NUMERIC + list(CATEGORIES)
ENGINEERED = ["avg_monthly_spend", "tickets_per_month", "is_new"]
COST_FN, COST_FP = 5, 1  # a missed churner costs 5x a wasted retention offer


def sample_data(n=5000, seed=42):
    """Synthetic customers. Replace with real data for real conclusions."""
    r = np.random.default_rng(seed)
    d = pd.DataFrame({
        "tenure_months": r.integers(0, 73, n),
        "monthly_charges": r.uniform(200, 2000, n).round(2),
        "support_tickets": r.poisson(1.5, n),
        "usage_hours": r.gamma(4, 15, n).round(1),
        "late_payments": r.poisson(0.6, n),
        **{c: r.choice(v, n) for c, v in CATEGORIES.items()},
    })
    d["total_charges"] = (d.monthly_charges * d.tenure_months * r.uniform(.9, 1.1, n)).round(2)
    z = (-1.2 - .04 * d.tenure_months + .0009 * d.monthly_charges + .4 * d.support_tickets
         - .012 * d.usage_hours + .5 * d.late_payments
         + 1.4 * (d.contract == "monthly") - .8 * (d.contract == "two_year"))
    d["churn"] = (r.random(n) < 1 / (1 + np.exp(-z))).astype(int)
    return d


def engineer(X):
    X = X.copy()
    tenure = X.tenure_months.clip(lower=1)
    X["avg_monthly_spend"] = X.total_charges / tenure
    X["tickets_per_month"] = X.support_tickets / tenure
    X["is_new"] = (X.tenure_months < 6).astype(int)
    return X


def build(estimator):
    prep = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
         NUMERIC + ENGINEERED),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                              OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
         list(CATEGORIES)),
    ])
    return Pipeline([("features", FunctionTransformer(engineer)), ("prep", prep),
                     ("model", estimator)])


def scores(y, p, threshold):
    pred = (p >= threshold).astype(int)
    return {"accuracy": accuracy_score(y, pred), "precision": precision_score(y, pred, zero_division=0),
            "recall": recall_score(y, pred), "f1": f1_score(y, pred),
            "roc_auc": roc_auc_score(y, p), "confusion_matrix": confusion_matrix(y, pred).tolist()}


def best_threshold(y, p):
    grid = np.arange(.05, .96, .01)
    cost = [COST_FN * ((p < t) & (y == 1)).sum() + COST_FP * ((p >= t) & (y == 0)).sum() for t in grid]
    return float(round(grid[int(np.argmin(cost))], 2))


def train(data):
    data = data.dropna(subset=["churn"]).drop_duplicates()
    X, y = data[RAW], data.churn.astype(int)
    X_fit, X_test, y_fit, y_test = train_test_split(X, y, test_size=.2, stratify=y, random_state=42)
    X_train, X_val, y_train, y_val = train_test_split(X_fit, y_fit, test_size=.25, stratify=y_fit, random_state=42)
    candidates = {
        "logistic_regression": LogisticRegression(max_iter=1000),
        "random_forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=5, random_state=42),
        "xgboost": XGBClassifier(n_estimators=200, max_depth=3, learning_rate=.05,
                                 subsample=.9, random_state=42, eval_metric="logloss"),
    }
    results, fitted = {}, {}
    for name, est in candidates.items():
        model = build(est).fit(X_train, y_train)
        p = model.predict_proba(X_val)[:, 1]
        t = best_threshold(y_val.to_numpy(), p)
        cost = COST_FN * ((p < t) & (y_val == 1)).sum() + COST_FP * ((p >= t) & (y_val == 0)).sum()
        results[name] = {"threshold": t, "cost": int(cost), "validation": scores(y_val, p, t),
                         "test": scores(y_test, model.predict_proba(X_test)[:, 1], t)}
        fitted[name] = model
    best = min(results, key=lambda n: results[n]["cost"])  # chosen on validation only
    model = fitted[best]
    background = model[:-1].transform(X_train.sample(min(100, len(X_train)), random_state=42))
    meta = {"version": datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f"), "best_model": best,
            "threshold": results[best]["threshold"], "rows": len(data),
            "churn_rate": float(y.mean()), "models": results}
    test_t = model[:-1].transform(X_test.sample(min(500, len(X_test)), random_state=42))
    values, names = _shap(model, background, test_t)
    meta["global_importance"] = _group(np.abs(values).mean(axis=0), names)
    ARTIFACTS.mkdir(exist_ok=True)
    joblib.dump({"model": model, "background": background, "meta": meta}, ARTIFACTS / "model.joblib")
    (ARTIFACTS / "metrics.json").write_text(json.dumps(meta, indent=2))
    load.cache_clear()
    return meta


@lru_cache(maxsize=1)
def load():
    return joblib.load(ARTIFACTS / "model.joblib")  # only load artifacts you created


def _shap(model, background, transformed):
    est = model[-1]
    names = model.named_steps["prep"].get_feature_names_out()
    if isinstance(est, LogisticRegression):
        values = shap.LinearExplainer(est, background).shap_values(transformed)
    else:
        values = shap.TreeExplainer(est).shap_values(transformed)
    values = np.asarray(values)
    return (values[:, :, 1] if values.ndim == 3 else values), names


def _group(values, names):
    """Fold one-hot columns back into their source feature."""
    out = {}
    for name, v in zip(names, values):
        col = name.split("__", 1)[1]
        col = next((c for c in CATEGORIES if col.startswith(c + "_")), col)
        out[col] = out.get(col, 0.0) + float(v)
    return dict(sorted(out.items(), key=lambda kv: -abs(kv[1])))


def predict(rows):
    a = load()
    probs = a["model"].predict_proba(pd.DataFrame(rows)[RAW])[:, 1]
    t = a["meta"]["threshold"]
    return [{"probability": float(p), "will_churn": bool(p >= t),
             "risk": "high" if p >= max(t, .5) else "medium" if p >= t else "low",
             "model_version": a["meta"]["version"]} for p in probs]


def explain(row):
    a = load()
    transformed = a["model"][:-1].transform(pd.DataFrame([row])[RAW])
    values, names = _shap(a["model"], a["background"], transformed)
    units = "probability" if a["meta"]["best_model"] == "random_forest" else "log-odds"
    return {"units": units, "contributions": _group(values[0], names)}
