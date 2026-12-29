import { useState } from "react";
import { useReceipts } from "./hooks/useReceipts";
import { EMPTY_FILTERS, type ReceiptFilters as Filters } from "./types";
import { ReceiptFilters } from "./components/ReceiptFilters";
import { ReceiptTable } from "./components/ReceiptTable";
import { AttachmentUpload } from "./components/AttachmentUpload";
import { ErrorBanner } from "./components/ErrorBanner";

export default function App() {
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const [uploadReceiptId, setUploadReceiptId] = useState<number>(1);
  const { query, hasPrev, hasNext, goNext, goPrev } = useReceipts(filters);
  const receipts = query.data?.items ?? [];

  return (
    <div className="app">
      <header className="app-header">
        <h1>报销附件工作台</h1>
        <p>筛选报销单、查看跨年日期区间并上传附件。</p>
      </header>

      <ReceiptFilters value={filters} onChange={setFilters} />

      <div className="summary-bar">
        <span data-testid="total-count">共 {query.data?.total ?? 0} 条</span>
        <span>当前第 {hasPrev ? "2" : "1"} 页</span>
      </div>

      {query.error ? <ErrorBanner message={query.error.message} /> : null}

      <ReceiptTable receipts={receipts} loading={query.isLoading} />

      <div className="pagination">
        <button type="button" onClick={goPrev} disabled={!hasPrev}>
          上一页
        </button>
        <button
          type="button"
          onClick={goNext}
          disabled={!hasNext || query.isFetching}
        >
          下一页
        </button>
      </div>

      <AttachmentUpload
        receipts={receipts}
        receiptId={uploadReceiptId}
        onReceiptChange={setUploadReceiptId}
      />
    </div>
  );
}
