import type { Attachment, ReceiptFilters, ReceiptList } from "../types";

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(status: number, message: string, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function apiUrl(path: string): string {
  const base = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";
  if (base) {
    return `${base.replace(/\/$/, "")}${path}`;
  }
  if (typeof window !== "undefined" && window.location) {
    return new URL(path, window.location.origin).toString();
  }
  return path;
}

async function parseError(resp: Response): Promise<ApiError> {
  let body: unknown = null;
  try {
    body = await resp.json();
  } catch {
    body = null;
  }
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    const record = detail as { code?: string; message?: string };
    return new ApiError(
      resp.status,
      record.message ?? `请求失败（${resp.status}）`,
      record.code,
    );
  }
  if (typeof detail === "string") {
    return new ApiError(resp.status, detail);
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: string };
    return new ApiError(
      resp.status,
      first.msg ?? `请求失败（${resp.status}）`,
    );
  }
  return new ApiError(resp.status, `请求失败（${resp.status}）`);
}

export async function fetchReceipts(
  filters: ReceiptFilters,
  cursor: string | null,
  signal?: AbortSignal,
): Promise<ReceiptList> {
  const params = new URLSearchParams();
  if (filters.q.trim()) params.set("q", filters.q.trim());
  if (filters.status) params.set("status", filters.status);
  if (filters.dateFrom) params.set("date_from", filters.dateFrom);
  if (filters.dateTo) params.set("date_to", filters.dateTo);
  if (filters.reimburserId) params.set("reimburser_id", filters.reimburserId);
  if (cursor) params.set("cursor", cursor);
  params.set("limit", "8");
  const resp = await fetch(apiUrl(`/api/receipts?${params.toString()}`), {
    signal,
  });
  if (!resp.ok) {
    throw await parseError(resp);
  }
  return (await resp.json()) as ReceiptList;
}

export async function uploadAttachment(
  receiptId: number,
  file: File,
): Promise<Attachment> {
  const form = new FormData();
  form.append("file", file);
  const resp = await fetch(apiUrl(`/api/receipts/${receiptId}/attachments`), {
    method: "POST",
    body: form,
  });
  if (!resp.ok) {
    throw await parseError(resp);
  }
  return (await resp.json()) as Attachment;
}
