"use client";

import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, Td, Th, THead } from "@/components/ui/table";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { InterviewRead } from "@/types/api";
import Link from "next/link";
import { useEffect, useState } from "react";

export default function InterviewHistoryPage() {
  const [items, setItems] = useState<InterviewRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<InterviewRead[]>("/api/v1/interview/history")
      .then((res) => setItems(res.data))
      .catch((err) => setError(apiErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <PageHeader
          eyebrow="Interview"
          title="Interview history"
          description="Review past mock interviews, rubric scores, and transcripts."
        />
        <Button asChild>
          <Link href="/interview">Start new interview</Link>
        </Button>
      </div>
      {error ? <p className="text-sm text-rose-200">{error}</p> : null}
      {loading ? (
        <Skeleton className="h-48" />
      ) : (
        <Card>
          <CardContent className="pt-4">
            {items.length ? (
              <Table>
                <THead>
                  <tr>
                    <Th>Type</Th>
                    <Th>Mode</Th>
                    <Th>Status</Th>
                    <Th>Score</Th>
                    <Th>Date</Th>
                    <Th>Report</Th>
                  </tr>
                </THead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id}>
                      <Td className="capitalize">{item.interview_type.replace("_", " ")}</Td>
                      <Td className="capitalize">{item.mode}</Td>
                      <Td>
                        <Badge>{item.status}</Badge>
                      </Td>
                      <Td>{item.overall_score != null ? `${Math.round(item.overall_score)}/100` : "—"}</Td>
                      <Td>{new Date(item.created_at).toLocaleDateString()}</Td>
                      <Td>
                        <Button size="sm" variant="secondary" asChild>
                          <Link href={`/interview/results?id=${item.id}`}>View report</Link>
                        </Button>
                      </Td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            ) : (
              <p className="py-6 text-sm text-slate-400">No interview sessions recorded yet.</p>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
