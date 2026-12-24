import Link from "next/link";
import "./globals.css";

export const metadata = { title: "Churn Insights" };

export default function Layout({ children }) {
  return (
    <html lang="en">
      <body className="bg-slate-50 text-slate-900">
        <nav className="flex gap-6 border-b border-slate-200 bg-white px-6 py-3 font-medium">
          <Link href="/">Dashboard</Link>
          <Link href="/customers">Customers</Link>
        </nav>
        <main className="mx-auto max-w-5xl space-y-4 p-4">{children}</main>
      </body>
    </html>
  );
}
