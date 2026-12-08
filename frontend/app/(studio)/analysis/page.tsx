"use client";

import { PageHeader } from "@/components/layout/page-header";
import { ScoreGauge, ScoreRow } from "@/components/metrics/metric-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { InfoDialog } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { AnalysisDetailResponse, JobDescriptionRead, ResumeRead } from "@/types/api";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

function AnalysisContent() {
  const searchParams = useSearchParams();
  const requestedId = searchParams.get("id");

  const [resumes, setResumes] = useState<ResumeRead[]>([]);
  const [jobs, setJobs] = useState<JobDescriptionRead[]>([]);
  const [history, setHistory] = useState<AnalysisDetailResponse[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [selectedJobId, setSelectedJobId] = useState("");
  const [current, setCurrent] = useState<AnalysisDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get<ResumeRead[]>("/api/v1/resume/history"),
      api.get<JobDescriptionRead[]>("/api/v1/jobs"),
      api.get<AnalysisDetailResponse[]>("/api/v1/analysis/history"),
    ])
      .then(([resRes, jobRes, histRes]) => {
        if (!active) return;
        setResumes(resRes.data);
        setJobs(jobRes.data);
        setHistory(histRes.data);
        if (resRes.data[0]) setSelectedResumeId(resRes.data[0].id);
        if (jobRes.data[0]) setSelectedJobId(jobRes.data[0].id);
        if (requestedId) {
          const found = histRes.data.find((h) => h.analysis.id === requestedId);
          setCurrent(found ?? histRes.data[0] ?? null);
        } else {
          setCurrent(histRes.data[0] ?? null);
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(apiErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [requestedId]);

  async function runAnalysis() {
    if (!selectedResumeId || !selectedJobId) return;
    setRunning(true);
    setError(null);
    try {
      const res = await api.post<AnalysisDetailResponse>("/api/v1/analysis/analyze", {
        resume_id: selectedResumeId,
        job_description_id: selectedJobId,
      });
      setCurrent(res.data);
      setHistory((prev) => [res.data, ...prev]);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setRunning(false);
    }
  }

  if (loading) {
    return <Skeleton className="h-80" />;
  }

  const a = current?.analysis;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <PageHeader
          eyebrow="ATS Analysis"
          title="Resume & job compatibility"
          description="Select an uploaded resume and a saved job description to compute an explainable compatibility estimate."
        />
        <InfoDialog title="Scoring methodology" trigger={<Button variant="secondary">Scoring method</Button>}>
          <p className="text-sm leading-6 text-slate-300">
            {current?.analysis.notes ??
              "Uses either the resume-grouped RandomForestRegressor (if validated) or the documented transparent weighted baseline over skill coverage, TF-IDF similarity, project relevance, structure, education, and experience."}
          </p>
          <p className="mt-3 text-xs text-slate-400">
            {current?.disclaimer ??
              "Application-defined compatibility estimate derived from Dataset A similarity signals. Not an employer ATS or hiring probability."}
          </p>
        </InfoDialog>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Run new compatibility check</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 md:grid-cols-[1fr_1fr_auto] md:items-end">
          <div>
            <label className="mb-1 block text-xs text-slate-400">Resume</label>
            <select
              value={selectedResumeId}
              onChange={(e) => setSelectedResumeId(e.target.value)}
              className="w-full rounded-2xl border border-white/15 bg-[#091426] px-3 py-2 text-sm text-white"
            >
              {resumes.length === 0 ? <option value="">No resumes uploaded</option> : null}
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename} ({r.parse_status})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Target job description</label>
            <select
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="w-full rounded-2xl border border-white/15 bg-[#091426] px-3 py-2 text-sm text-white"
            >
              {jobs.length === 0 ? <option value="">No job descriptions saved</option> : null}
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title} {j.company ? `(${j.company})` : ""}
                </option>
              ))}
            </select>
          </div>
          <Button onClick={runAnalysis} disabled={!selectedResumeId || !selectedJobId || running}>
            {running ? "Analyzing…" : "Run ATS analysis"}
          </Button>
        </CardContent>
      </Card>

      {error ? <p className="text-sm text-rose-200">{error}</p> : null}

      {history.length > 1 ? (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-400">Recent runs:</span>
          {history.slice(0, 6).map((item) => (
            <Button
              key={item.analysis.id}
              size="sm"
              variant={current?.analysis.id === item.analysis.id ? "default" : "secondary"}
              onClick={() => setCurrent(item)}
            >
              {item.job_title ?? "Role"} · {Math.round(item.analysis.compatibility_score ?? 0)}
            </Button>
          ))}
        </div>
      ) : null}

      {a ? (
        <>
          <div className="grid gap-4 lg:grid-cols-[0.8fr_1.2fr]">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <CardTitle>{current?.job_title ?? "Compatibility score"}</CardTitle>
                  <Badge>{a.scoring_method ?? "transparent_baseline"}</Badge>
                </div>
              </CardHeader>
              <CardContent>
                <ScoreGauge value={Math.round(a.compatibility_score ?? 0)} caption="Compatibility estimate / 100" />
                <p className="mt-3 text-center text-xs text-slate-400">
                  Resume: {current?.resume_filename ?? "Selected resume"} · Model: {a.model_version ?? "v1"}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Feature breakdown</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <ScoreRow label="Skill match" value={Math.round(a.skill_match_percent ?? 0)} />
                <ScoreRow label="Semantic similarity (TF-IDF)" value={Math.round(a.semantic_similarity ?? 0)} />
                <ScoreRow label="Project relevance" value={Math.round(a.project_relevance ?? 0)} />
                <ScoreRow label="Resume structure" value={Math.round(a.structure_score ?? 0)} />
                <ScoreRow label="Education alignment" value={Math.round(a.education_alignment ?? 0)} />
                <ScoreRow label="Experience alignment" value={Math.round(a.experience_alignment ?? 0)} />
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader>
                <CardTitle>Matched skills ({a.matched_skills?.length ?? 0})</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                {(a.matched_skills ?? []).length
                  ? (a.matched_skills ?? []).map((skill) => <Badge key={skill}>{skill}</Badge>)
                  : <p className="text-sm text-slate-400">None detected</p>}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Partial skills ({a.partial_skills?.length ?? 0})</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                {(a.partial_skills ?? []).length
                  ? (a.partial_skills ?? []).map((skill) => <Badge key={skill}>{skill}</Badge>)
                  : <p className="text-sm text-slate-400">None</p>}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Missing skills ({a.missing_skills?.length ?? 0})</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                {(a.missing_skills ?? []).length
                  ? (a.missing_skills ?? []).map((skill) => <Badge key={skill}>{skill}</Badge>)
                  : <p className="text-sm text-slate-400">No missing skills!</p>}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Improvement suggestions</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm text-slate-300">
              <ul className="list-disc space-y-2 pl-5">
                {(a.recommendations ?? []).map((rec) => (
                  <li key={rec}>{rec}</li>
                ))}
              </ul>
              <div className="flex flex-wrap gap-2 pt-2">
                <Button size="sm" asChild>
                  <Link href={`/skills?analysis_id=${a.id}`}>View Skill Gap Dashboard</Link>
                </Button>
                <Button size="sm" variant="secondary" asChild>
                  <Link href="/roadmap">Generate Learning Roadmap</Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        </>
      ) : (
        <Card>
          <CardContent className="py-8 text-sm text-slate-300">
            No ATS analyses yet. Upload a resume and save a job description, then click <strong>Run ATS analysis</strong>.
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export default function AnalysisPage() {
  return (
    <Suspense fallback={<Skeleton className="h-80" />}>
      <AnalysisContent />
    </Suspense>
  );
}
