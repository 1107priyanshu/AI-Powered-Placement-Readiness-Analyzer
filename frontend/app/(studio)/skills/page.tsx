"use client";

import { PageHeader } from "@/components/layout/page-header";
import { ScoreRow } from "@/components/metrics/metric-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, Td, Th, THead } from "@/components/ui/table";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { SkillsSummaryResponse } from "@/types/api";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

function SkillsContent() {
  const searchParams = useSearchParams();
  const analysisId = searchParams.get("analysis_id");
  const [summary, setSummary] = useState<SkillsSummaryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const query = analysisId ? `?analysis_id=${encodeURIComponent(analysisId)}` : "";
    api
      .get<SkillsSummaryResponse>(`/api/v1/skills/summary${query}`)
      .then((res) => setSummary(res.data))
      .catch((err) => setError(apiErrorMessage(err)));
  }, [analysisId]);

  if (error) return <p className="text-sm text-rose-200">{error}</p>;
  if (!summary) return <Skeleton className="h-72" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader
          eyebrow="Skills"
          title="Skill gap analysis"
          description={
            summary.job_title
              ? `Comparing your extracted resume skills against "${summary.job_title}".`
              : "Run an ATS analysis to inspect matched, partially matched, and missing skills."
          }
        />
        <Button asChild>
          <Link href="/roadmap">Build roadmap from gaps</Link>
        </Button>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
        <Card>
          <CardHeader>
            <CardTitle>Skill coverage · {Math.round(summary.coverage_percent)}%</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <ScoreRow label={`Overall coverage (${summary.matched_count} matched / ${summary.partial_count} partial / ${summary.missing_count} missing)`} value={Math.round(summary.coverage_percent)} />
            {summary.gaps.length ? (
              <Table>
                <THead>
                  <tr>
                    <Th>Skill</Th>
                    <Th>Status</Th>
                    <Th>Priority</Th>
                    <Th>Evidence</Th>
                  </tr>
                </THead>
                <tbody>
                  {summary.gaps.map((gap) => (
                    <tr key={gap.id}>
                      <Td className="font-medium text-white">{gap.skill_name}</Td>
                      <Td>
                        <Badge>{gap.status}</Badge>
                      </Td>
                      <Td className="capitalize">{gap.priority ?? "medium"}</Td>
                      <Td className="text-xs text-slate-300">{gap.resume_evidence}</Td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            ) : (
              <p className="text-sm text-slate-400">No skill gaps recorded yet.</p>
            )}
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Suggested learning topics</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-slate-300">
              <ul className="list-disc space-y-2 pl-5">
                {summary.suggested_topics.map((topic) => (
                  <li key={topic}>{topic}</li>
                ))}
              </ul>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recommended projects</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-slate-300">
              <ul className="list-disc space-y-2 pl-5">
                {summary.recommended_projects.map((project) => (
                  <li key={project}>{project}</li>
                ))}
              </ul>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function SkillsPage() {
  return (
    <Suspense fallback={<Skeleton className="h-72" />}>
      <SkillsContent />
    </Suspense>
  );
}
