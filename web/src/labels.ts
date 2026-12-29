export const STATUS_LABELS: Record<string, string> = {
  draft: "草稿",
  submitted: "已提交",
  approved: "已批准",
  paid: "已打款",
  rejected: "已驳回",
};

export const STATUS_OPTIONS: Array<[string, string]> = Object.entries(
  STATUS_LABELS,
);

export const REIMBURSERS: Array<[string, string]> = [
  ["1", "张敏"],
  ["2", "李强"],
  ["3", "王芳"],
];

export function formatAmount(cents: number): string {
  return `¥${(cents / 100).toFixed(2)}`;
}
