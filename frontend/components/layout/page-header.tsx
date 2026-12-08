import type { ReactNode } from "react";

export function PageHeader({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <header className="mb-6 max-w-3xl">
      <p className="text-xs uppercase tracking-[0.2em] text-sky-300">{eyebrow}</p>
      <h1 className="mt-2 font-display text-3xl tracking-tight md:text-4xl">{title}</h1>
      <p className="mt-3 text-sm leading-6 text-slate-300 md:text-base">{description}</p>
    </header>
  );
}

export function SamplePanel({ children }: { children: ReactNode }) {
  return (
    <section className="space-y-4">
      <div className="rounded-2xl border border-amber-300/30 bg-amber-300/10 px-4 py-3 text-sm leading-6 text-amber-50">
        Layout preview from <span className="font-medium">frontend/lib/sample-ui.ts</span>. These figures are not
        model output, not your account, and not stored in PostgreSQL.
      </div>
      {children}
    </section>
  );
}
