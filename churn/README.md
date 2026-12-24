# Customer Churn Prediction System

Logistic Regression, Random Forest and XGBoost, SHAP explanations, Django REST API, Next.js dashboard.

## Run with Docker
    cp .env.example .env      # change every password and the secret key
    docker compose up --build
Open http://localhost:3000 and sign in with ADMIN_USER / ADMIN_PASSWORD.

## Run locally
    pip install -r requirements.txt
    cd backend
    export DEBUG=1 ADMIN_USER=admin ADMIN_PASSWORD=pick-one SEED_DEMO=1
    python manage.py migrate && python manage.py train && python manage.py seed
    python manage.py test api
    python manage.py runserver
    # second terminal
    cd frontend && npm ci && npm run dev

## Your own data
CSV columns: tenure_months, monthly_charges, total_charges, support_tickets, usage_hours,
late_payments, contract (monthly/yearly/two_year), payment_method (card/bank_transfer/upi/cash),
internet_service (fiber/dsl/none), churn (0/1).

    python manage.py train --csv data.csv     # or --from-db (customers with a known churn value)
    python manage.py seed                     # re-score customers

Restart the server after retraining. In Docker: `docker compose cp data.csv backend:/tmp/`, then
`docker compose exec backend python manage.py train --csv /tmp/data.csv`, then
`docker compose restart backend` (startup re-scores).

## API
All need `Authorization: Token <token>` from `POST /api/auth/login/`.
`POST /api/predict/`, `POST /api/predict/bulk/`, `/api/customers/` (CRUD),
`GET /api/explain/{prediction_id}/`, `GET /api/model/metrics/`, `GET /api/dashboard/`.

## Notes
- The bundled data is **synthetic**; its metrics say nothing about real customers.
- Model and threshold are chosen on a validation split (missed churner costs 5x a false alarm,
  set `COST_FN`/`COST_FP` in `ml/pipeline.py`); test metrics are reporting only.
- Every signed-in user can edit all customers; add roles before multi-team use.
- Not included: data-drift monitoring, HTTPS (put a TLS proxy in front before going online).
