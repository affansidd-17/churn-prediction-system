"use client";
import { useCallback, useEffect, useState } from "react";

export async function api(path, body) {
  const token = sessionStorage.getItem("token");
  const res = await fetch(`/api/${path}`, {
    method: body ? "POST" : "GET",
    headers: { "Content-Type": "application/json", ...(token && { Authorization: `Token ${token}` }) },
    body: body && JSON.stringify(body),
  });
  if (res.status === 401) {
    sessionStorage.removeItem("token");
    location.href = "/login";
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || data.non_field_errors?.[0] || `Request failed (${res.status})`);
  return data;
}

export function useApi(path) {
  const [state, setState] = useState({});
  const reload = useCallback(
    () => api(path).then((data) => setState({ data }), (e) => setState({ error: e.message })),
    [path]
  );
  useEffect(() => { reload(); }, [reload]);
  return { ...state, reload };
}

export const pct = (x) => `${(x * 100).toFixed(1)}%`;
export const riskColor = { high: "text-red-600", medium: "text-amber-600", low: "text-emerald-600" };
