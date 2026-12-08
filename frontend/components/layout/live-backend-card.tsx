"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useBackendStatus } from "@/hooks/use-backend-status";

export function LiveBackendCard() {
  const { health, meta, error } = useBackendStatus();
  return (
    <Card>
      <CardHeader>
        <CardTitle>Live API</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 text-sm text-slate-300">
        {error ? <p className="text-rose-200">{error}</p> : null}
        {!error && !health ? <p>Contacting the FastAPI server…</p> : null}
        {health ? (
          <dl className="grid gap-2 sm:grid-cols-2">
            <div>
              <dt className="text-slate-400">Status</dt>
              <dd>{health.status}</dd>
            </div>
            <div>
              <dt className="text-slate-400">Database</dt>
              <dd>{health.database}</dd>
            </div>
            <div>
              <dt className="text-slate-400">Phase</dt>
              <dd>{health.phase}</dd>
            </div>
            <div>
              <dt className="text-slate-400">Model loaded</dt>
              <dd>{health.model_loaded ? "yes" : "no"}</dd>
            </div>
          </dl>
        ) : null}
        {meta ? <p className="pt-2 leading-6">{meta.scoring_note}</p> : null}
      </CardContent>
    </Card>
  );
}
