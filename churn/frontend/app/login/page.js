"use client";
import { useState } from "react";
import { api } from "../../lib/api";

export default function Login() {
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    try {
      const { token } = await api("auth/login/", Object.fromEntries(new FormData(e.target)));
      sessionStorage.setItem("token", token);
      location.href = "/";
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form onSubmit={submit} className="card mx-auto mt-16 flex max-w-xs flex-col gap-3">
      <h1 className="text-xl font-semibold">Sign in</h1>
      <input name="username" placeholder="Username" required className="rounded border p-2" />
      <input name="password" type="password" placeholder="Password" required className="rounded border p-2" />
      <button className="btn">Sign in</button>
      {error && <p className="text-red-600">{error}</p>}
    </form>
  );
}
