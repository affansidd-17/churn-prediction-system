"use client";
import { use, useEffect, useState } from "react";
import { api, pct, riskColor, useApi } from "../../../lib/api";

const FIELDS = ["tenure_months", "monthly_charges", "total_charges", "support_tickets", "usage_hours",
  "late_payments", "contract", "payment_method", "internet_service"];

export default function Customer({ params }) {
  const { id } = use(params);
  const { data: c, error, reload } = useApi(`customers/${id}/`);
  const [shap, setShap] = useState();
  const [message, setMessage] = useState("");
  const predictionId = c?.latest_prediction?.id;

  useEffect(() => {
    if (predictionId) api(`explain/${predictionId}/`).then(setShap, (e) => setMessage(e.message));
  }, [predictionId]);

  if (error) return <p className="text-red-600">{error}</p>;
  if (!c) return <p>Loading…</p>;
  const p = c.latest_prediction;
  const max = shap && Math.max(...Object.values(shap.contributions).map(Math.abs), 1e-9);

  async function predict() {
    try {
      setMessage("");
      await api("predict/", { customer_id: c.id });
      await reload();
    } catch (e) {
      setMessage(e.message);
    }
  }

  return (
    <>
      <div className="card">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-semibold">{c.name}</h1>
          <button className="btn" onClick={predict}>Predict now</button>
        </div>
        {p && <p className={`text-3xl font-semibold ${riskColor[p.risk]}`}>{pct(p.probability)} · {p.risk} risk</p>}
        <dl className="mt-3 grid grid-cols-2 gap-2 text-sm md:grid-cols-3">
          {FIELDS.map((f) => <div key={f}><dt className="text-slate-500">{f}</dt><dd>{c[f]}</dd></div>)}
        </dl>
        <p className="text-red-600">{message}</p>
      </div>
      {shap && (
        <div className="card">
          <h2 className="font-semibold">Why this prediction (SHAP, {shap.units})</h2>
          <p className="text-sm text-slate-500">Red raises churn risk, green lowers it.</p>
          {Object.entries(shap.contributions).map(([f, v]) => (
            <div key={f} className="flex items-center gap-2 text-sm">
              <span className="w-40 shrink-0">{f}</span>
              <span className={`h-3 rounded ${v > 0 ? "bg-red-500" : "bg-emerald-500"}`}
                style={{ width: `${(Math.abs(v) / max) * 60}%` }} />
              <span>{v > 0 ? "+" : ""}{v.toFixed(3)}</span>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
