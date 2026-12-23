// One place for talking to the DriftWatch server. The browser sends the
// sign-in cookie automatically; nobody has to paste an API key.

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export const SIGNED_OUT_EVENT = "dw-signed-out";

function friendly(detail: unknown, status: number): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // FastAPI validation errors: [{loc: [..., "field"], msg: "..."}]
    const parts = detail.map((d: { loc?: unknown[]; msg?: string }) => {
      const field = Array.isArray(d.loc) ? String(d.loc[d.loc.length - 1]).replace(/_/g, " ") : "value";
      return `${field}: ${d.msg || "is not valid"}`;
    });
    return "Please check these fields. " + parts.join("; ");
  }
  if (detail && typeof detail === "object") return JSON.stringify(detail);
  if (status >= 500) return "Something went wrong on the server. Please try again in a moment.";
  return `Request failed (${status}).`;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      credentials: "same-origin",
      ...init,
      headers: { "Content-Type": "application/json", ...init.headers },
    });
  } catch {
    throw new ApiError("Can't reach the DriftWatch server. Check that it is running.", 0);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    if (response.status === 401 && !path.startsWith("/auth/")) window.dispatchEvent(new Event(SIGNED_OUT_EVENT));
    throw new ApiError(friendly(body.detail, response.status), response.status);
  }
  const type = response.headers.get("content-type") || "";
  return (type.includes("json") ? response.json() : response.text()) as Promise<T>;
}

export const post = <T,>(path: string, body: unknown = {}) => api<T>(path, { method: "POST", body: JSON.stringify(body) });

export function errorText(cause: unknown): string {
  return cause instanceof Error ? cause.message : "Something went wrong.";
}

export async function download(path: string, filename: string) {
  const response = await fetch(`/api/v1${path}`, { credentials: "same-origin" });
  if (!response.ok) throw new ApiError(`Download failed (${response.status}).`, response.status);
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export type User = { id: string; name: string; email: string; created_at?: string | null };
