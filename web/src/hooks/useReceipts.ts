import { useMemo, useState } from "react";
import { useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import { useEffect } from "react";
import { fetchReceipts } from "../api/client";
import type { ReceiptFilters, ReceiptList } from "../types";

interface CursorState {
  filtersKey: string;
  cursor: string | null;
}

export interface UseReceiptsResult {
  query: UseQueryResult<ReceiptList, Error>;
  cursor: string | null;
  hasPrev: boolean;
  hasNext: boolean;
  goNext: () => void;
  goPrev: () => void;
}

/**
 * 报销单列表查询。
 *
 * 关键约束：
 * 1. 筛选条件变化时，游标必须立即回到第一页（不沿用旧游标）；
 * 2. 旧筛选/旧游标的在途请求要取消，且旧响应不得覆盖新筛选的结果；
 * 3. queryKey 必须同时包含筛选条件与游标，避免跨筛选复用缓存。
 */
export function useReceipts(filters: ReceiptFilters): UseReceiptsResult {
  const queryClient = useQueryClient();
  const filtersKey = useMemo(() => JSON.stringify(filters), [filters]);
  const [state, setState] = useState<CursorState>({
    filtersKey,
    cursor: null,
  });

  // 筛选条件变化后，旧游标立即失效；下一次渲染的请求不会再带上它。
  const activeCursor =
    state.filtersKey === filtersKey ? state.cursor : null;

  useEffect(() => {
    // 只取消"旧筛选条件"对应的在途请求（含旧游标），不要误伤刚发起的新筛选请求。
    void queryClient.cancelQueries({
      queryKey: ["receipts"],
      predicate: (query) =>
        JSON.stringify(query.queryKey[1]) !== filtersKey,
    });
    setState((previous) =>
      previous.filtersKey === filtersKey && previous.cursor === null
        ? previous
        : { filtersKey, cursor: null },
    );
  }, [filtersKey, queryClient]);

  const query = useQuery<ReceiptList, Error>({
    queryKey: ["receipts", filters, activeCursor],
    queryFn: ({ signal }) => fetchReceipts(filters, activeCursor, signal),
    staleTime: 0,
  });

  const nextCursor = query.data?.next_cursor ?? null;

  return {
    query,
    cursor: activeCursor,
    hasPrev: activeCursor !== null,
    hasNext: nextCursor !== null,
    goNext: () => {
      if (nextCursor) {
        setState({ filtersKey, cursor: nextCursor });
      }
    },
    goPrev: () => {
      setState({ filtersKey, cursor: null });
    },
  };
}
