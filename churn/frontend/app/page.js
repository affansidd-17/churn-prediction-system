"use client";
import { pct, useApi } from "../lib/api";

const COLS = ["accuracy", "precision", "recall", "f1", "roc_auc"];

export default function Dashboard() {
  const { data: d, error } = useApi("dashboard/");
  const { data: m } = useApi("model/metrics/");
  if (error) return <p className="text-red-600">{error}</p>;
  if (!d || !m) return <p>Loading…</p>;
  const stats = [["Customers", d.customers], ["High risk", d.risk.high || 0],
    ["Medium risk", d.risk.medium || 0], ["Low risk", d.risk.low || 0]];
  const max = Math.max(...Object.values(m.global_importance));
  return (
    <>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {stats.map(([label, n]) => (
          <div key={label} className="card">
            <p className="text-sm text-slate-500">{label}</p>
            <p className="text-3xl font-semibold">{n}</p>
          </div>
        ))}
      </div>
      <div className="card overflow-x-auto">
        <h2 className="font-semibold">Model comparison (test set)</h2>
        <p className="text-sm text-slate-500">Selected: {m.best_model}, threshold {m.threshold}</p>
        <table className="w-full text-sm">
          <thead><tr><th>Model</th>{COLS.map((c) => <th key={c}>{c}</th>)}<th>TN / FP / FN / TP</th></tr></thead>
          <tbody>
            {Object.entries(m.models).map(([name, r]) => (
              <tr key={name} className={name === m.best_model ? "bg-indigo-50" : ""}>
                <td>{name}</td>
                {COLS.map((c) => <td key={c}>{pct(r.test[c])}</td>)}
                <td>{r.test.confusion_matrix.flat().join(" / ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="card">
        <h2 className="font-semibold">What drives churn predictions (mean |SHAP|)</h2>
        {Object.entries(m.global_importance).map(([f, v]) => (
          <div key={f} className="flex items-center gap-2 text-sm">
            <span className="w-40 shrink-0">{f}</span>
            <span className="h-3 rounded bg-indigo-500" style={{ width: `${(v / max) * 60}%` }} />
            <span>{v.toFixed(3)}</span>
          </div>
        ))}
      </div>
    </>
  );
}
