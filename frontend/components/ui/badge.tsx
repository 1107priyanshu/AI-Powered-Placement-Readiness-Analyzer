import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Badge({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <span className={cn("inline-flex rounded-full bg-white/10 px-2.5 py-1 text-xs text-slate-100", className)}>
      {children}
    </span>
  );
}
