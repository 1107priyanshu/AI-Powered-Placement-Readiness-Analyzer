"use client";

import { PageHeader } from "@/components/layout/page-header";
import { MetricCard } from "@/components/metrics/metric-card";
import { TrendChart } from "@/components/metrics/trend-chart";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { DashboardResponse, ReadinessScoreRead } from "@/types/api";
import Link from "next/link";
import { useEffect, useState } from "react";

export default function DashboardPage() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [history, setHistory] = useState<ReadinessScoreRead[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get<DashboardResponse>("/api/v1/dashboard"),
      api.get<ReadinessScoreRead[]>("/api/v1/readiness/history"),
    ])
      .then(([dashRes, histRes]) => {
        if (!active) return;
        setData(dashRes.data);
        setHistory(histRes.data);
      })
      .catch((err) => {
        if (!active) return;
        setError(apiErrorMessage(err));
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) {
    return (
      <div className="space-y-4">
        <PageHeader eyebrow="Dashboard" title="Workspace overview" description="Unable to load dashboard metrics." />
        <p className="text-sm text-rose-200">{error}</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  const trendData = history.map((item, idx) => ({
    label: `#${idx + 1}`,
    index: Math.round(item.index_value * 10) / 10,
  }));

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Dashboard"
        title={`Welcome back, ${data.user.full_name}`}
        description={data.disclaimer}
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Placement Readiness Index"
          value={`${Math.round(data.readiness.index_value)}`}
          hint="Weighted composite (0–100)"
        />
        <MetricCard
          label="Latest ATS Compatibility"
          value={data.latest_analysis?.compatibility_score != null ? `${Math.round(data.latest_analysis.compatibility_score)}` : "—"}
          hint={data.latest_analysis?.scoring_method ? `Method: ${data.latest_analysis.scoring_method}` : "Run an analysis"}
        />
        <MetricCard
          label="Skill Coverage"
          value={`${Math.round(data.skill_overview.coverage_percent)}%`}
          hint={`${data.skill_overview.matched} matched · ${data.skill_overview.missing} missing`}
        />
        <MetricCard
          label="Interview & Roadmap"
          value={data.interview_summary.evaluated_sessions ? `${Math.round(data.interview_summary.latest_score)}` : "—"}
          hint={`Roadmap: ${data.roadmap_progress.completed_tasks}/${data.roadmap_progress.total_tasks} tasks`}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.4fr_0.8fr]">
        <Card>
          <CardHeader>
            <CardTitle>Readiness trend</CardTitle>
          </CardHeader>
          <CardContent>
            <TrendChart data={trendData} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recommended next steps</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-slate-300">
            {data.next_steps.length ? (
              data.next_steps.map((step) => (
                <p key={step} className="rounded-2xl border border-white/10 bg-white/5 px-3 py-2">
                  {step}
                </p>
              ))
            ) : (
              <p>All core workflow milestones have initial entries. Keep iterating on mock interviews and roadmap tasks.</p>
            )}
            <div className="flex flex-wrap gap-2 pt-2">
              <Button size="sm" asChild>
                <Link href="/resume/upload">Upload resume</Link>
              </Button>
              <Button size="sm" variant="secondary" asChild>
                <Link href="/analysis">Run ATS check</Link>
              </Button>
              <Button size="sm" variant="secondary" asChild>
                <Link href="/interview">Mock interview</Link>
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Recent activity</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-slate-300">
            {data.recent_activity.length ? (
              data.recent_activity.map((item) => (
                <div key={item.id} className="border-b border-white/10 pb-2 last:border-none">
                  <p>{item.summary}</p>
                  <p className="text-xs text-slate-400">{new Date(item.created_at).toLocaleString()}</p>
                </div>
              ))
            ) : (
              <p className="text-slate-400">No activity recorded yet.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Previous ATS analyses</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-slate-300">
            {data.recent_analyses.length ? (
              data.recent_analyses.map((a) => (
                <Link
                  key={a.id}
                  href={`/analysis?id=${a.id}`}
                  className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/5 px-3 py-2 hover:bg-white/10"
                >
                  <span className="truncate">{a.scoring_method ?? "analysis"}</span>
                  <Badge>{Math.round(a.compatibility_score ?? 0)}/100</Badge>
                </Link>
              ))
            ) : (
              <p className="text-slate-400">No analyses run yet.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent interviews</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-slate-300">
            {data.recent_interviews.length ? (
              data.recent_interviews.map((iv) => (
                <Link
                  key={iv.id}
                  href={`/interview/results?id=${iv.id}`}
                  className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/5 px-3 py-2 hover:bg-white/10"
                >
                  <span className="capitalize">
                    {iv.interview_type.replace("_", " ")} ({iv.mode})
                  </span>
                  <Badge>{iv.overall_score != null ? `${Math.round(iv.overall_score)}/100` : iv.status}</Badge>
                </Link>
              ))
            ) : (
              <p className="text-slate-400">No mock interviews yet.</p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
