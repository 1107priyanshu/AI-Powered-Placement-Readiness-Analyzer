"use client";

import { PageHeader } from "@/components/layout/page-header";
import { ScoreGauge, ScoreRow } from "@/components/metrics/metric-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { InterviewDetailResponse, InterviewRead } from "@/types/api";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

function InterviewResultsContent() {
  const searchParams = useSearchParams();
  const requestedId = searchParams.get("id");
  const [detail, setDetail] = useState<InterviewDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        let targetId = requestedId;
        if (!targetId) {
          const hist = await api.get<InterviewRead[]>("/api/v1/interview/history");
          const completed = hist.data.find((i) => i.status === "completed") ?? hist.data[0];
          targetId = completed?.id ?? null;
        }
        if (!targetId) {
          setLoading(false);
          return;
        }
        const res = await api.get<InterviewDetailResponse>(`/api/v1/interview/${targetId}`);
        setDetail(res.data);
      } catch (err) {
        setError(apiErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    void load();
  }, [requestedId]);

  if (loading) return <Skeleton className="h-72" />;
  if (error) return <p className="text-sm text-rose-200">{error}</p>;

  if (!detail) {
    return (
      <div className="space-y-4">
        <PageHeader eyebrow="Interview" title="Interview report" description="Complete a mock interview to see your rubric feedback." />
        <Button asChild>
          <Link href="/interview">Start mock interview</Link>
        </Button>
      </div>
    );
  }

  const overallFeedback = detail.feedback.find((f) => f.question_id === null) ?? detail.feedback[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader
          eyebrow="Interview report"
          title={`${detail.interview.interview_type.replace("_", " ").toUpperCase()} interview evaluation`}
          description={overallFeedback?.comments ?? "Rubric breakdown across all 5 evaluation criteria."}
        />
        <Button asChild>
          <Link href="/interview">New mock interview</Link>
        </Button>
      </div>

      <div className="grid gap-4 lg:grid-cols-[0.75fr_1.25fr]">
        <Card>
          <CardContent className="pt-6">
            <ScoreGauge value={Math.round(detail.interview.overall_score ?? 0)} caption={`Overall score (${detail.interview.mode})`} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>5-Criterion rubric</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <ScoreRow label="Technical accuracy" value={Math.round(overallFeedback?.technical_accuracy ?? 0)} />
            <ScoreRow label="Relevance" value={Math.round(overallFeedback?.relevance ?? 0)} />
            <ScoreRow label="Completeness" value={Math.round(overallFeedback?.completeness ?? 0)} />
            <ScoreRow label="Communication clarity" value={Math.round(overallFeedback?.communication_clarity ?? 0)} />
            <ScoreRow label="Problem solving" value={Math.round(overallFeedback?.problem_solving ?? 0)} />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Strengths</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-slate-300">
            <ul className="list-disc space-y-1 pl-5">
              {(overallFeedback?.strengths ?? []).map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Weaknesses</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-slate-300">
            <ul className="list-disc space-y-1 pl-5">
              {(overallFeedback?.weaknesses ?? []).map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Improvement suggestions</CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-slate-300">
            <ul className="list-disc space-y-1 pl-5">
              {(overallFeedback?.suggestions ?? []).map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Question-by-question transcript & feedback</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {detail.questions.map((q) => {
            const ans = detail.answers.find((a) => a.question_id === q.id);
            const fb = detail.feedback.find((f) => f.question_id === q.id);
            return (
              <div key={q.id} className="rounded-2xl border border-white/10 bg-white/5 p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium text-white">
                    Q{q.order_index}. {q.prompt}
                  </p>
                  <Badge>{q.source}</Badge>
                </div>
                <p className="text-sm text-slate-300">
                  <span className="text-sky-300">Your answer: </span>
                  {ans?.transcript ?? "No answer recorded."}
                </p>
                {fb?.comments ? <p className="text-xs text-teal-200">{fb.comments}</p> : null}
              </div>
            );
          })}
        </CardContent>
      </Card>
    </div>
  );
}

export default function InterviewResultsPage() {
  return (
    <Suspense fallback={<Skeleton className="h-72" />}>
      <InterviewResultsContent />
    </Suspense>
  );
}
