import { useState } from "react";
import { useQuery, type UseQueryResult } from "@tanstack/react-query";
import { fetchReceipts } from "../api/client";
import type { ReceiptFilters, ReceiptList } from "../types";

export interface UseReceiptsResult {
  query: UseQueryResult<ReceiptList, Error>;
  cursor: string | null;
  hasPrev: boolean;
  hasNext: boolean;
  goNext: () => void;
  goPrev: () => void;
}

/**
 * 报销单列表查询（初始版本）。
 * 缺陷：
 * 1. 筛选条件变化时没有清空游标，用户会在新筛选下沿用旧游标（空页）；
 * 2. queryKey 未包含日期条件，切换日期时复用旧结果；
 * 3. 没有取消旧筛选的在途请求。
 */
export function useReceipts(filters: ReceiptFilters): UseReceiptsResult {
  const [cursor, setCursor] = useState<string | null>(null);
  const query = useQuery<ReceiptList, Error>({
    queryKey: ["receipts", filters.q, filters.status, filters.reimburserId, cursor],
    queryFn: () => fetchReceipts(filters, cursor),
    staleTime: 0,
  });

  const nextCursor = query.data?.next_cursor ?? null;

  return {
    query,
    cursor,
    hasPrev: cursor !== null,
    hasNext: nextCursor !== null,
    goNext: () => {
      if (nextCursor) {
        setCursor(nextCursor);
      }
    },
    goPrev: () => {
      setCursor(null);
    },
  };
}
