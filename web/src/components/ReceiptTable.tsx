import type { Receipt } from "../types";
import { STATUS_LABELS, formatAmount } from "../labels";

interface Props {
  receipts: Receipt[];
  loading: boolean;
}

export function ReceiptTable({ receipts, loading }: Props) {
  if (loading) {
    return (
      <div role="status" className="loading">
        加载中…
      </div>
    );
  }
  if (!receipts.length) {
    return (
      <div data-testid="empty-state" className="empty">
        当前筛选条件下没有报销单
      </div>
    );
  }
  return (
    <table className="receipt-table">
      <thead>
        <tr>
          <th>编号</th>
          <th>标题</th>
          <th>负责人</th>
          <th>金额</th>
          <th>费用日期</th>
          <th>状态</th>
        </tr>
      </thead>
      <tbody>
        {receipts.map((receipt) => (
          <tr key={receipt.id} data-testid="receipt-row">
            <td>{receipt.code}</td>
            <td>{receipt.title}</td>
            <td>{receipt.reimburser_name ?? "未分配"}</td>
            <td>{formatAmount(receipt.amount_cents)}</td>
            <td>{receipt.expense_date}</td>
            <td>{STATUS_LABELS[receipt.status] ?? receipt.status}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
