"use client";

import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, Td, Th, THead } from "@/components/ui/table";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { ResumeDetailResponse, ResumeRead } from "@/types/api";
import Link from "next/link";
import { useEffect, useState } from "react";

export default function ResumeHistoryPage() {
  const [resumes, setResumes] = useState<ResumeRead[]>([]);
  const [selected, setSelected] = useState<ResumeDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<ResumeRead[]>("/api/v1/resume/history")
      .then((res) => setResumes(res.data))
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  async function inspectResume(id: string) {
    try {
      const res = await api.get<ResumeDetailResponse>(`/api/v1/resume/${id}`);
      setSelected(res.data);
    } catch (err) {
      setError(apiErrorMessage(err));
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader
          eyebrow="Resumes"
          title="Resume history"
          description="All resumes uploaded to your account. Inspect extracted JSON or run a compatibility analysis."
        />
        <Button asChild>
          <Link href="/resume/upload">Upload new resume</Link>
        </Button>
      </div>
      {error ? <p className="text-sm text-rose-200">{error}</p> : null}
      {loading ? (
        <Skeleton className="h-48" />
      ) : (
        <Card>
          <CardContent className="pt-4">
            {resumes.length ? (
              <Table>
                <THead>
                  <tr>
                    <Th>File</Th>
                    <Th>Status</Th>
                    <Th>Size</Th>
                    <Th>Uploaded</Th>
                    <Th>Action</Th>
                  </tr>
                </THead>
                <tbody>
                  {resumes.map((resume) => (
                    <tr key={resume.id}>
                      <Td>{resume.original_filename}</Td>
                      <Td>
                        <Badge>{resume.parse_status}</Badge>
                      </Td>
                      <Td>{Math.max(1, Math.round(resume.file_size_bytes / 1024))} KB</Td>
                      <Td>{new Date(resume.created_at).toLocaleDateString()}</Td>
                      <Td>
                        <Button size="sm" variant="secondary" onClick={() => inspectResume(resume.id)}>
                          Inspect JSON
                        </Button>
                      </Td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            ) : (
              <p className="py-6 text-sm text-slate-400">No resumes uploaded yet.</p>
            )}
          </CardContent>
        </Card>
      )}

      {selected ? (
        <Card>
          <CardHeader>
            <CardTitle>Extracted profile: {selected.resume.original_filename}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-slate-300">
            <div className="flex flex-wrap gap-2">
              {selected.skills.map((skill) => (
                <Badge key={skill}>{skill}</Badge>
              ))}
            </div>
            <pre className="max-h-72 overflow-auto rounded-2xl bg-slate-950/70 p-4 text-xs text-slate-200">
              {JSON.stringify(selected.profile?.structured_profile ?? selected.profile, null, 2)}
            </pre>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
