export { API_BASE_URL, TOKEN_STORAGE_KEY, api, apiErrorMessage, getWsBaseUrl } from "@/lib/api-client";

export type HealthPayload = {
  status: string;
  service: string;
  environment: string;
  database: string;
  model_loaded: boolean;
  phase: string;
};

export type MetaPayload = {
  service: string;
  version: string;
  api_prefix: string;
  model_loaded: boolean;
  scoring_note: string;
  max_upload_mb: number;
};
