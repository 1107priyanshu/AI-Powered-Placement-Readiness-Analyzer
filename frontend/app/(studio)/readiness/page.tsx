"use client";

import { PageHeader } from "@/components/layout/page-header";
import { ScoreGauge, ScoreRow } from "@/components/metrics/metric-card";
import { TrendChart } from "@/components/metrics/trend-chart";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { ReadinessSummaryResponse } from "@/types/api";
import { useEffect, useState } from "react";

export default function ReadinessPage() {
  const [data, setData] = useState<ReadinessSummaryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<ReadinessSummaryResponse>("/api/v1/readiness")
      .then((res) => setData(res.data))
      .catch((err) => setError(apiErrorMessage(err)));
  }, []);

  if (error) return <p className="text-sm text-rose-200">{error}</p>;
  if (!data) return <Skeleton className="h-80" />;

  const latest = data.latest;
  const trendData = data.history.map((item, idx) => ({
    label: `#${idx + 1}`,
    index: Math.round(item.index_value * 10) / 10,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Readiness"
        title="Placement readiness report"
        description={data.disclaimer}
      />
      <div className="grid gap-4 lg:grid-cols-[0.75fr_1.25fr]">
        <Card>
          <CardContent className="pt-6">
            <ScoreGauge value={Math.round(latest.index_value)} caption={`Formula ${latest.formula_version} · /100`} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Component scores</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <ScoreRow label="Resume compatibility (30%)" value={Math.round(latest.resume_component)} />
            <ScoreRow label="Skill readiness (30%)" value={Math.round(latest.skill_component)} />
            <ScoreRow label="Interview performance (25%)" value={Math.round(latest.interview_component)} />
            <ScoreRow label="Preparation progress (15%)" value={Math.round(latest.preparation_component)} />
          </CardContent>
        </Card>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Historical improvement</CardTitle>
        </CardHeader>
        <CardContent>
          <TrendChart data={trendData} />
        </CardContent>
      </Card>
    </div>
  );
}
