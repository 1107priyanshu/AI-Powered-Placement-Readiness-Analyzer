"use client";

import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Textarea } from "@/components/ui/input";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { JobDescriptionRead, PredefinedRoleRead } from "@/types/api";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

const schema = z.object({
  title: z.string().min(2, "Enter a job title."),
  company: z.string().optional(),
  raw_text: z.string().min(40, "Paste at least 40 characters of the job description."),
  source: z.enum(["pasted", "predefined"]),
});

type JobFormValues = z.infer<typeof schema>;

export default function JobPage() {
  const [catalog, setCatalog] = useState<PredefinedRoleRead[]>([]);
  const [savedJobs, setSavedJobs] = useState<JobDescriptionRead[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const form = useForm<JobFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { title: "", company: "", raw_text: "", source: "pasted" },
  });

  useEffect(() => {
    Promise.all([
      api.get<PredefinedRoleRead[]>("/api/v1/jobs/catalog"),
      api.get<JobDescriptionRead[]>("/api/v1/jobs"),
    ])
      .then(([catRes, jobsRes]) => {
        setCatalog(catRes.data);
        setSavedJobs(jobsRes.data);
      })
      .catch((err) => setErrorMsg(apiErrorMessage(err)));
  }, []);

  function applyPredefined(role: PredefinedRoleRead) {
    form.setValue("title", role.title);
    form.setValue("raw_text", role.sample_description);
    form.setValue("source", "predefined");
  }

  async function onSubmit(values: JobFormValues) {
    setMessage(null);
    setErrorMsg(null);
    try {
      const res = await api.post<JobDescriptionRead>("/api/v1/jobs", values);
      setSavedJobs((prev) => [res.data, ...prev]);
      setMessage(`Saved "${res.data.title}" (${res.data.required_skills?.length ?? 0} required skills extracted).`);
    } catch (err) {
      setErrorMsg(apiErrorMessage(err));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Job description"
        title="Target role & requirements"
        description="Paste a real job posting or prefill from the Dataset B role catalog. Required skills, education, experience, and responsibilities are extracted automatically."
      />

      <div>
        <p className="mb-2 text-xs uppercase tracking-wider text-slate-400">Predefined roles (seeded catalog)</p>
        <div className="flex flex-wrap gap-2">
          {catalog.slice(0, 10).map((role) => (
            <Button key={role.title} type="button" variant="secondary" size="sm" onClick={() => applyPredefined(role)}>
              {role.title}
            </Button>
          ))}
        </div>
      </div>

      <Card>
        <CardContent className="pt-5">
          <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
            <input type="hidden" {...form.register("source")} />
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <Label htmlFor="title">Job title</Label>
                <Input id="title" placeholder="Backend Developer" {...form.register("title")} />
                <p className="mt-1 text-xs text-rose-200">{form.formState.errors.title?.message}</p>
              </div>
              <div>
                <Label htmlFor="company">Company (optional)</Label>
                <Input id="company" placeholder="Acme Tech" {...form.register("company")} />
              </div>
            </div>
            <div>
              <Label htmlFor="raw_text">Job description</Label>
              <Textarea
                id="raw_text"
                rows={7}
                {...form.register("raw_text")}
                placeholder="Paste responsibilities, required skills, preferred skills, and qualifications."
              />
              <p className="mt-1 text-xs text-rose-200">{form.formState.errors.raw_text?.message}</p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Button type="submit" disabled={form.formState.isSubmitting}>
                {form.formState.isSubmitting ? "Extracting & saving…" : "Save job description"}
              </Button>
              <Button type="button" variant="secondary" asChild>
                <Link href="/analysis">Go to ATS Analysis →</Link>
              </Button>
            </div>
            {message ? <p className="text-sm text-teal-200">{message}</p> : null}
            {errorMsg ? <p className="text-sm text-rose-200">{errorMsg}</p> : null}
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Saved job descriptions ({savedJobs.length})</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {savedJobs.length ? (
            savedJobs.map((job) => (
              <div key={job.id} className="rounded-2xl border border-white/10 bg-white/5 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-medium text-white">
                      {job.title} {job.company ? `· ${job.company}` : ""}
                    </p>
                    <p className="text-xs text-slate-400">
                      {job.experience_requirements ?? "Experience unspecified"} · {job.education_requirements ?? "Education unspecified"}
                    </p>
                  </div>
                  <Badge>{job.source}</Badge>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {(job.required_skills ?? []).map((skill) => (
                    <Badge key={skill}>{skill}</Badge>
                  ))}
                </div>
              </div>
            ))
          ) : (
            <p className="text-sm text-slate-400">No job descriptions saved yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
