// One error type for every failed request, so the interface can tell "too many requests" from
// "the server is down" without reading response bodies in components.

export class ApiError extends Error {
  readonly status: number;
  readonly code: string | undefined;

  constructor(status: number, code?: string) {
    super(code ? `${String(status)} ${code}` : String(status));
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

interface Result<T> {
  data?: T;
  error?: unknown;
  response: Response;
}

function codeOf(error: unknown): string | undefined {
  if (typeof error !== "object" || error === null || !("error" in error)) return undefined;
  const body = error.error;
  if (typeof body !== "object" || body === null || !("code" in body)) return undefined;
  return typeof body.code === "string" ? body.code : undefined;
}

/** The data of a successful openapi-fetch result; anything else throws an `ApiError`. */
export function unwrap<T>(result: Result<T>): T {
  if (result.data !== undefined) return result.data;
  throw new ApiError(result.response.status, codeOf(result.error));
}

export type ErrorKind = "rateLimited" | "notFound" | "server" | "network";

export function errorKind(error: unknown): ErrorKind {
  if (error instanceof ApiError) {
    if (error.status === 429) return "rateLimited";
    if (error.status === 404) return "notFound";
    return "server";
  }
  return "network";
}
