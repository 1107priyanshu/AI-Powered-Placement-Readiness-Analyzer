"use client";

import { useEffect, useState } from "react";
import { api, apiErrorMessage } from "@/lib/api";
import type { BackendHealth, BackendMeta } from "@/types/api";

type Status = {
  health: BackendHealth | null;
  meta: BackendMeta | null;
  error: string | null;
  loading: boolean;
};

export function useBackendStatus(): Status {
  const [state, setState] = useState<Status>({ health: null, meta: null, error: null, loading: true });

  useEffect(() => {
    let active = true;
    Promise.all([api.get<BackendHealth>("/api/v1/health"), api.get<BackendMeta>("/api/v1/meta")])
      .then(([health, meta]) => {
        if (!active) return;
        setState({ health: health.data, meta: meta.data, error: null, loading: false });
      })
      .catch((error: unknown) => {
        if (!active) return;
        setState({ health: null, meta: null, error: apiErrorMessage(error), loading: false });
      });
    return () => {
      active = false;
    };
  }, []);

  return state;
}
