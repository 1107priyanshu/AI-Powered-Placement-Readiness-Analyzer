"use client";

import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { TabContent, TabList, TabRoot, TabTrigger } from "@/components/ui/tabs";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { LearningRoadmapRead, RoadmapTaskRead } from "@/types/api";
import { useEffect, useState } from "react";

export default function RoadmapPage() {
  const [roadmap, setRoadmap] = useState<LearningRoadmapRead | null>(null);
  const [focus, setFocus] = useState("");
  const [weeks, setWeeks] = useState(4);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<LearningRoadmapRead | null>("/api/v1/roadmap")
      .then((res) => setRoadmap(res.data))
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  async function generate() {
    setGenerating(true);
    setError(null);
    setMessage(null);
    try {
      const res = await api.post<LearningRoadmapRead>("/api/v1/roadmap/generate", {
        focus: focus.trim() || null,
        weeks,
      });
      setRoadmap(res.data);
      setMessage(`Generated roadmap (${res.data.generated_by}).`);
    } catch (err) {
      setError(apiErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  }

  async function toggleTask(task: RoadmapTaskRead) {
    setError(null);
    try {
      const res = await api.patch<RoadmapTaskRead>(`/api/v1/roadmap/tasks/${task.id}`, {
        completed: !task.completed,
      });
      setRoadmap((prev) =>
        prev
          ? {
              ...prev,
              tasks: prev.tasks.map((t) => (t.id === task.id ? res.data : t)),
            }
          : prev,
      );
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  if (loading) return <Skeleton className="h-72" />;

  const tasks = roadmap?.tasks ?? [];
  const completedCount = tasks.filter((t) => t.completed).length;
  const pct = tasks.length ? Math.round((completedCount / tasks.length) * 100) : 0;
  const weekNumbers = Array.from(new Set(tasks.map((t) => t.week_number))).sort((a, b) => a - b);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Roadmap"
        title="Personalized learning roadmap"
        description="Generate a weekly preparation schedule from your latest skill gaps and mark tasks complete to update your Readiness Index."
      />

      <Card>
        <CardContent className="grid gap-4 pt-5 md:grid-cols-[1fr_140px_auto] md:items-end">
          <div>
            <Label htmlFor="focus">Focus role or topic (optional)</Label>
            <Input
              id="focus"
              value={focus}
              onChange={(e) => setFocus(e.target.value)}
              placeholder="e.g. Backend Python + System Design"
            />
          </div>
          <div>
            <Label htmlFor="weeks">Weeks</Label>
            <Input
              id="weeks"
              type="number"
              min={1}
              max={12}
              value={weeks}
              onChange={(e) => setWeeks(Math.max(1, Math.min(12, Number(e.target.value) || 4)))}
            />
          </div>
          <Button type="button" onClick={generate} disabled={generating}>
            {generating ? "Generating…" : roadmap ? "Regenerate roadmap" : "Generate roadmap"}
          </Button>
        </CardContent>
      </Card>

      {message ? <p className="text-sm text-teal-200">{message}</p> : null}
      {error ? <p className="text-sm text-rose-200">{error}</p> : null}

      {roadmap ? (
        <>
          <Card>
            <CardHeader>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <CardTitle>{roadmap.title}</CardTitle>
                <Badge>{roadmap.generated_by}</Badge>
              </div>
              {roadmap.summary ? <p className="text-sm text-slate-300">{roadmap.summary}</p> : null}
            </CardHeader>
            <CardContent className="space-y-2">
              <div className="flex justify-between text-xs text-slate-400">
                <span>Completion progress</span>
                <span>
                  {completedCount} of {tasks.length} tasks ({pct}%)
                </span>
              </div>
              <Progress value={pct} />
            </CardContent>
          </Card>

          {weekNumbers.length ? (
            <TabRoot defaultValue={`week-${weekNumbers[0]}`}>
              <TabList>
                {weekNumbers.map((wk) => (
                  <TabTrigger key={wk} value={`week-${wk}`}>
                    Week {wk}
                  </TabTrigger>
                ))}
              </TabList>
              {weekNumbers.map((wk) => (
                <TabContent key={wk} value={`week-${wk}`} className="mt-4 space-y-3">
                  {tasks
                    .filter((t) => t.week_number === wk)
                    .map((task) => (
                      <Card key={task.id}>
                        <CardContent className="flex flex-col gap-3 pt-5 sm:flex-row sm:items-center sm:justify-between">
                          <label className="flex cursor-pointer items-start gap-3 text-sm">
                            <input
                              type="checkbox"
                              className="mt-1 h-4 w-4"
                              checked={task.completed}
                              onChange={() => toggleTask(task)}
                            />
                            <span>
                              <span className={task.completed ? "line-through text-slate-400" : "font-medium text-white"}>
                                {task.title}
                              </span>
                              {task.description ? (
                                <span className="mt-1 block text-xs text-slate-300">{task.description}</span>
                              ) : null}
                              <span className="mt-1 block text-xs text-slate-400">
                                {task.estimated_hours ?? 2} hrs · {task.task_type}
                              </span>
                            </span>
                          </label>
                          <Badge>{task.priority}</Badge>
                        </CardContent>
                      </Card>
                    ))}
                </TabContent>
              ))}
            </TabRoot>
          ) : null}
        </>
      ) : (
        <Card>
          <CardContent className="py-8 text-sm text-slate-300">
            No learning roadmap generated yet. Click <strong>Generate roadmap</strong> above.
          </CardContent>
        </Card>
      )}
    </div>
  );
}
