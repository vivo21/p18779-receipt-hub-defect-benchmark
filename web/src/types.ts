export type ReceiptStatus =
  | "draft"
  | "submitted"
  | "approved"
  | "paid"
  | "rejected";

export interface Receipt {
  id: number;
  code: string;
  title: string;
  reimburser_id: number;
  reimburser_name?: string | null;
  amount_cents: number;
  expense_date: string;
  status: ReceiptStatus;
  memo?: string | null;
  created_at?: string | null;
}

export interface ReceiptList {
  items: Receipt[];
  total: number;
  next_cursor: string | null;
}

export interface ReceiptFilters {
  q: string;
  status: string;
  dateFrom: string;
  dateTo: string;
  reimburserId: string;
}

export const EMPTY_FILTERS: ReceiptFilters = {
  q: "",
  status: "",
  dateFrom: "",
  dateTo: "",
  reimburserId: "",
};

export interface Attachment {
  id: number;
  receipt_id: number;
  filename: string;
  stored_name: string;
  size_bytes: number;
  sha256: string;
  content_type: string;
}
