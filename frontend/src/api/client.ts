import type {
  ApiErrorBody,
  HealthResponse,
  RecommendationResponse,
  UserPreferences,
} from "../types/api";

const BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"
).replace(/\/$/, "");

const API_PREFIX = `${BASE_URL}/api/v1`;

export class ApiClientError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly body?: ApiErrorBody,
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

function formatValidationDetail(body: ApiErrorBody): string {
  const { detail } = body;
  if (!detail) return "Validation failed";
  if (typeof detail === "string") return detail;
  return detail
    .map((item) => `${item.loc.join(".")}: ${item.msg}`)
    .join("; ");
}

async function request<T>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const url = `${API_PREFIX}${path}`;
  let response: Response;

  try {
    response = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options?.headers,
      },
    });
  } catch {
    throw new ApiClientError(
      `Cannot reach API at ${BASE_URL}. Start the backend: python scripts/run_api.py`,
      0,
    );
  }

  const text = await response.text();
  let body: ApiErrorBody | undefined;
  if (text) {
    try {
      body = JSON.parse(text) as ApiErrorBody;
    } catch {
      body = { detail: text };
    }
  }

  if (!response.ok) {
    const message =
      body && body.detail
        ? typeof body.detail === "string"
          ? body.detail
          : formatValidationDetail(body)
        : `Request failed (${response.status})`;

    if (response.status === 503) {
      throw new ApiClientError(
        "Restaurant store not loaded. Run: python scripts/ingest.py",
        503,
        body,
      );
    }
    if (response.status === 502) {
      throw new ApiClientError(
        message || "LLM provider unavailable. Try again later.",
        502,
        body,
      );
    }
    if (response.status === 422) {
      throw new ApiClientError(
        formatValidationDetail(body ?? {}),
        422,
        body,
      );
    }

    throw new ApiClientError(message, response.status, body);
  }

  return (text ? JSON.parse(text) : {}) as T;
}

export function getApiBaseUrl(): string {
  return BASE_URL;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const url = `${API_PREFIX}/health`;
  let response: Response;
  try {
    response = await fetch(url);
  } catch {
    throw new ApiClientError(
      `Cannot reach API at ${BASE_URL}. Start the backend: python scripts/run_api.py`,
      0,
    );
  }
  const text = await response.text();
  const data = (text ? JSON.parse(text) : {}) as HealthResponse;
  // Backend returns 503 when store not loaded — still a valid health payload
  if (response.status === 200 || response.status === 503) {
    return data;
  }
  throw new ApiClientError(`Health check failed (${response.status})`, response.status);
}

export async function fetchLocations(): Promise<string[]> {
  return request<string[]>("/metadata/locations");
}

export async function fetchCuisines(): Promise<string[]> {
  return request<string[]>("/metadata/cuisines");
}

export async function postRecommendations(
  preferences: UserPreferences,
): Promise<RecommendationResponse> {
  return request<RecommendationResponse>("/recommendations", {
    method: "POST",
    body: JSON.stringify(preferences),
  });
}
