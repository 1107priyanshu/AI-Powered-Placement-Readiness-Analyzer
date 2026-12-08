import Link from "next/link";
import type { ReactNode } from "react";

export function AuthCard({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-4 py-10">
      <Link href="/" className="mb-6 text-sm text-sky-300 hover:text-sky-200">
        ← Back home
      </Link>
      <div className="glass rounded-3xl p-6">
        <h1 className="font-display text-3xl">{title}</h1>
        <p className="mt-2 mb-6 text-sm text-slate-300">{subtitle}</p>
        {children}
      </div>
    </main>
  );
}

export function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return <p className="mt-1 text-xs text-rose-200">{message}</p>;
}
