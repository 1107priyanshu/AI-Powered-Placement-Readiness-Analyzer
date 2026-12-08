"use client";

import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import {
  Briefcase,
  ClipboardCheck,
  FileUp,
  Gauge,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  Route,
  Settings,
  Sparkles,
  UserRound,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";

const links = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/resume/upload", label: "Resume upload", icon: FileUp },
  { href: "/resume/history", label: "Resume history", icon: History },
  { href: "/jobs/new", label: "Job description", icon: Briefcase },
  { href: "/analysis", label: "ATS results", icon: Gauge },
  { href: "/skills", label: "Skill gaps", icon: Sparkles },
  { href: "/interview", label: "Mock interview", icon: Mic },
  { href: "/interview/results", label: "Interview results", icon: ClipboardCheck },
  { href: "/interview/history", label: "Interview history", icon: History },
  { href: "/readiness", label: "Readiness report", icon: Gauge },
  { href: "/roadmap", label: "Learning roadmap", icon: Route },
  { href: "/profile", label: "Profile", icon: UserRound },
  { href: "/settings", label: "Settings", icon: Settings },
];

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav className="space-y-1">
      {links.map((link) => {
        const active = pathname === link.href;
        const Icon = link.icon;
        return (
          <Link
            key={link.href}
            href={link.href}
            onClick={onNavigate}
            className={cn(
              "flex items-center gap-3 rounded-2xl px-3 py-2 text-sm text-slate-300 transition hover:bg-white/5",
              active && "bg-white/10 text-white shadow-[inset_0_0_0_1px_rgba(125,168,255,0.35)]",
            )}
          >
            <Icon className="h-4 w-4 text-sky-300" />
            {link.label}
          </Link>
        );
      })}
    </nav>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const { user, loading, logout } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-white/10 bg-[#08111f]/95 p-4 lg:flex">
        <Brand />
        <div className="mt-6 flex-1 overflow-y-auto pr-1">
          <NavLinks />
        </div>
        {user ? (
          <div className="mt-4 border-t border-white/10 pt-3">
            <p className="truncate text-xs font-medium text-white">{user.full_name}</p>
            <p className="truncate text-xs text-slate-400">{user.email}</p>
          </div>
        ) : null}
      </aside>
      {open ? (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button className="absolute inset-0 bg-slate-950/70" aria-label="Close menu" onClick={() => setOpen(false)} />
          <aside className="relative flex h-full w-72 flex-col bg-[#08111f] p-4">
            <div className="mb-4 flex items-center justify-between">
              <Brand />
              <button aria-label="Close menu" onClick={() => setOpen(false)} className="rounded-full p-2 hover:bg-white/10">
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto pr-1">
              <NavLinks onNavigate={() => setOpen(false)} />
            </div>
          </aside>
        </div>
      ) : null}
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-white/10 bg-[#07111f]/80 px-4 py-3 backdrop-blur md:px-8">
          <div className="flex items-center gap-3">
            <button className="rounded-full p-2 hover:bg-white/10 lg:hidden" aria-label="Open menu" onClick={() => setOpen(true)}>
              <Menu className="h-5 w-5" />
            </button>
            <p className="text-sm text-slate-300">
              {user ? `Signed in as ${user.full_name}` : "Checking session…"}
            </p>
          </div>
          <div className="flex items-center gap-3">
            {user ? (
              <Button variant="ghost" size="sm" onClick={logout}>
                <LogOut className="h-4 w-4" />
                Sign out
              </Button>
            ) : (
              <Link href="/login" className="text-sm text-sky-300">
                Sign in
              </Link>
            )}
          </div>
        </header>
        <main className="px-4 py-6 md:px-8">
          {loading ? (
            <div className="space-y-4">
              <Skeleton className="h-10 w-64" />
              <div className="grid gap-4 md:grid-cols-4">
                <Skeleton className="h-28" />
                <Skeleton className="h-28" />
                <Skeleton className="h-28" />
                <Skeleton className="h-28" />
              </div>
              <Skeleton className="h-64" />
            </div>
          ) : user ? (
            children
          ) : (
            <p className="text-sm text-slate-300">Redirecting to sign in…</p>
          )}
        </main>
      </div>
    </div>
  );
}

function Brand() {
  return (
    <Link href="/" className="font-display text-sm font-semibold tracking-tight">
      Placement Readiness
    </Link>
  );
}
