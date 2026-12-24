"use client";
import Link from "next/link";
import { useState } from "react";
import { api, pct, riskColor, useApi } from "../../lib/api";

export default function Customers() {
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState("");
  const { data, error, reload } = useApi(`customers/?sort=risk&page=${page}`);
  if (error) return <p className="text-red-600">{error}</p>;
  if (!data) return <p>Loading…</p>;

  async function rescore() {
    try {
      const r = await api("predict/bulk/", { customer_ids: data.results.map((c) => c.id) });
      setMessage(`Scored ${r.predictions.length} customers`);
      reload();
    } catch (e) {
      setMessage(e.message);
    }
  }

  return (
    <div className="card overflow-x-auto">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Customer risk ({data.count})</h1>
        <button className="btn" onClick={rescore} disabled={!data.results.length}>Re-score this page</button>
      </div>
      <p className="text-sm text-slate-500">{message}</p>
      <table className="w-full text-sm">
        <thead><tr><th>Name</th><th>Contract</th><th>Tenure</th><th>Churn probability</th><th>Risk</th></tr></thead>
        <tbody>
          {data.results.map((c) => {
            const p = c.latest_prediction;
            return (
              <tr key={c.id} className="border-t border-slate-100">
                <td><Link className="text-indigo-600 underline" href={`/customers/${c.id}`}>{c.name}</Link></td>
                <td>{c.contract}</td>
                <td>{c.tenure_months} mo</td>
                <td>{p ? pct(p.probability) : "—"}</td>
                <td className={riskColor[p?.risk]}>{p?.risk || "unscored"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <div className="mt-3 flex gap-2">
        <button className="btn" disabled={!data.previous} onClick={() => setPage(page - 1)}>Previous</button>
        <button className="btn" disabled={!data.next} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </div>
  );
}
