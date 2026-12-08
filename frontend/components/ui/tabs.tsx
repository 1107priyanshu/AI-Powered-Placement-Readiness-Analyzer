"use client";

import type { ReactNode } from "react";
import * as Tabs from "@radix-ui/react-tabs";
import { cn } from "@/lib/utils";

export const TabRoot = Tabs.Root;

export function TabList({ children }: { children: ReactNode }) {
  return (
    <Tabs.List className="flex flex-wrap gap-2 rounded-2xl bg-white/5 p-1">
      {children}
    </Tabs.List>
  );
}

export function TabTrigger({ value, children }: { value: string; children: ReactNode }) {
  return (
    <Tabs.Trigger
      value={value}
      className={cn(
        "rounded-full px-4 py-2 text-sm text-slate-300 data-[state=active]:bg-white data-[state=active]:text-slate-950",
      )}
    >
      {children}
    </Tabs.Trigger>
  );
}

export const TabContent = Tabs.Content;
