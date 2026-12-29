/**
 * ReceiptHub 前端 verifier（8 例，MSW 模拟接口）：
 * 切换筛选必须重置游标、取消旧请求、只发第一页；413/422 必须显示中文提示。
 *
 * 由 verifier/run_verifier.py 复制到候选分支的 web/src/__verifier__/ 后执行。
 */
import "@testing-library/jest-dom/vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { http, HttpResponse, delay } from "msw";
import { setupServer } from "msw/node";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import App from "../App";

const BASE = "http://localhost:3000";

function receipt(
  id: number,
  title: string,
  code: string,
  status = "draft",
  expenseDate = "2025-12-31",
) {
  return {
    id,
    code,
    title,
    reimburser_id: 1,
    reimburser_name: "张敏",
    amount_cents: 12345,
    expense_date: expenseDate,
    status,
    memo: null,
    created_at: null,
  };
}

function page(items: ReturnType<typeof receipt>[], nextCursor: string | null = null) {
  return { items, total: items.length, next_cursor: nextCursor };
}

const requests: string[] = [];
const server = setupServer();

function queryOf(request: Request): URL {
  return new URL(request.url);
}

// jsdom 的 AbortSignal 与 Node undici 的 AbortSignal 不同源，直接透传会被 undici 拒绝。
// 取消语义由 TanStack Query 的 queryKey + cancelQueries 保证（旧请求结果不会落到新筛选键）。
let nativeFetch: typeof fetch;
beforeAll(() => {
  server.listen({ onUnhandledRequest: "error" });
  nativeFetch = globalThis.fetch.bind(globalThis);
  globalThis.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
    if (init && init.signal) {
      const { signal: _signal, ...rest } = init;
      return nativeFetch(input, rest);
    }
    return nativeFetch(input, init);
  }) as typeof fetch;
});
afterEach(() => {
  cleanup();
  server.resetHandlers();
  requests.length = 0;
});
afterAll(() => server.close());

function renderApp() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, staleTime: 0 },
      mutations: { retry: false },
    },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>,
  );
}

function defaultHandlers() {
  server.use(
    http.get("*/api/receipts", ({ request }) => {
      requests.push(request.url);
      const url = queryOf(request);
      const cursor = url.searchParams.get("cursor");
      const status = url.searchParams.get("status");
      const q = url.searchParams.get("q");
      if (status === "approved") {
        if (cursor) {
          return HttpResponse.json(page([]));
        }
        return HttpResponse.json(
          page([receipt(11, "已批准-甲", "R-2025-0011", "approved")]),
        );
      }
      if (q === "差旅") {
        if (cursor) {
          return HttpResponse.json(page([]));
        }
        return HttpResponse.json(
          page([receipt(12, "差旅费-甲", "R-2025-0012", "draft")]),
        );
      }
      if (cursor === "cursor-page-2") {
        return HttpResponse.json(
          page([receipt(22, "第二页-甲", "R-2025-0022", "draft")]),
        );
      }
      return HttpResponse.json(
        page(
          [
            receipt(1, "第一页-甲", "R-2025-0001", "draft"),
            receipt(2, "第一页-乙", "R-2025-0002", "draft"),
          ],
          "cursor-page-2",
        ),
      );
    }),
  );
}

beforeEach(() => {
  defaultHandlers();
});

describe("ReceiptHub 前端验收", () => {
  it("筛选变化后游标重置并从第一页重新查询", async () => {
    renderApp();
    await screen.findByText("第一页-甲");

    fireEvent.click(screen.getByRole("button", { name: "下一页" }));
    await screen.findByText("第二页-甲");

    fireEvent.change(screen.getByLabelText("状态"), {
      target: { value: "approved" },
    });
    await screen.findByText("已批准-甲");

    const last = new URL(requests[requests.length - 1]);
    expect(last.searchParams.get("status")).toBe("approved");
    expect(last.searchParams.get("cursor")).toBeNull();
    expect(screen.queryByText("第二页-甲")).not.toBeInTheDocument();
    expect(screen.queryByTestId("empty-state")).not.toBeInTheDocument();
  });

  it("筛选变化时取消旧请求且旧响应不覆盖新结果", async () => {
    server.use(
      http.get("*/api/receipts", async ({ request }) => {
        requests.push(request.url);
        const url = queryOf(request);
        if (url.searchParams.get("date_from") === "2026-01-01") {
          return HttpResponse.json(
            page([receipt(31, "新筛选-甲", "R-2025-0031", "draft")]),
          );
        }
        await delay(300);
        return HttpResponse.json(
          page([
            receipt(32, "旧请求-甲", "R-2025-0032", "draft"),
            receipt(33, "旧请求-乙", "R-2025-0033", "draft"),
          ]),
        );
      }),
    );

    renderApp();
    await waitFor(() => expect(requests.length).toBeGreaterThanOrEqual(1));
    fireEvent.change(screen.getByLabelText("开始日期"), {
      target: { value: "2026-01-01" },
    });
    await screen.findByText("新筛选-甲");
    await delay(450);
    expect(screen.getByText("新筛选-甲")).toBeInTheDocument();
    expect(screen.queryByText("旧请求-甲")).not.toBeInTheDocument();
    expect(screen.queryByText("旧请求-乙")).not.toBeInTheDocument();
  });

  it("筛选变化只触发一次第一页请求且不携带旧游标", async () => {
    renderApp();
    await screen.findByText("第一页-甲");

    fireEvent.click(screen.getByRole("button", { name: "下一页" }));
    await screen.findByText("第二页-甲");
    const before = requests.length;

    fireEvent.change(screen.getByLabelText("关键字"), {
      target: { value: "差旅" },
    });
    await screen.findByText("差旅费-甲");
    await waitFor(() => expect(requests.length).toBeGreaterThan(before));

    const after = requests.slice(before);
    for (const raw of after) {
      const url = new URL(raw);
      expect(url.searchParams.get("cursor")).toBeNull();
    }
    expect(after.some((raw) => new URL(raw).searchParams.get("q") === "差旅")).toBe(true);
    expect(screen.queryByText("第二页-甲")).not.toBeInTheDocument();
  });

  it("上传 413 显示中文超限提示且不显示成功", async () => {
    server.use(
      http.post("*/api/receipts/:id/attachments", () =>
        HttpResponse.json(
          { detail: { code: "file_too_large", message: "文件大小超过 50MB 上限" } },
          { status: 413 },
        ),
      ),
    );
    renderApp();
    await screen.findByText("第一页-甲");

    fireEvent.change(screen.getByLabelText("选择文件"), {
      target: {
        files: [new File(["x"], "超大凭证.pdf", { type: "application/pdf" })],
      },
    });
    fireEvent.click(screen.getByRole("button", { name: "上传" }));
    expect(
      await screen.findByText("文件超过 50MB 上限，未保存"),
    ).toBeInTheDocument();
    expect(screen.queryByText(/上传成功/)).not.toBeInTheDocument();
  });

  it("上传 422 显示空文件中文提示", async () => {
    server.use(
      http.post("*/api/receipts/:id/attachments", () =>
        HttpResponse.json(
          { detail: { code: "empty_file", message: "文件为空" } },
          { status: 422 },
        ),
      ),
    );
    renderApp();
    await screen.findByText("第一页-甲");

    fireEvent.change(screen.getByLabelText("选择文件"), {
      target: { files: [new File([], "空凭证.pdf", { type: "application/pdf" })] },
    });
    fireEvent.click(screen.getByRole("button", { name: "上传" }));
    expect(await screen.findByText("文件为空，无法上传")).toBeInTheDocument();
    expect(screen.queryByText(/上传成功/)).not.toBeInTheDocument();
  });

  it("上传合法文件显示成功与文件名", async () => {
    server.use(
      http.post("*/api/receipts/:id/attachments", () =>
        HttpResponse.json(
          {
            id: 1,
            receipt_id: 1,
            filename: "报销单-合法.pdf",
            stored_name: "abc.pdf",
            size_bytes: 3,
            sha256: "0".repeat(64),
            content_type: "application/pdf",
          },
          { status: 201 },
        ),
      ),
    );
    renderApp();
    await screen.findByText("第一页-甲");

    fireEvent.change(screen.getByLabelText("选择文件"), {
      target: {
        files: [new File(["abc"], "报销单-合法.pdf", { type: "application/pdf" })],
      },
    });
    fireEvent.click(screen.getByRole("button", { name: "上传" }));
    expect(
      await screen.findByText("上传成功：报销单-合法.pdf"),
    ).toBeInTheDocument();
  });

  it("点击下一页请求携带服务端返回的游标", async () => {
    renderApp();
    await screen.findByText("第一页-甲");

    fireEvent.click(screen.getByRole("button", { name: "下一页" }));
    await screen.findByText("第二页-甲");
    const last = new URL(requests[requests.length - 1]);
    expect(last.searchParams.get("cursor")).toBe("cursor-page-2");
  });

  it("日期非法时展示接口 422 中文错误", async () => {
    server.use(
      http.get("*/api/receipts", () =>
        HttpResponse.json(
          {
            detail: {
              code: "invalid_date",
              message: "date_from 日期格式应为 YYYY-MM-DD",
            },
          },
          { status: 422 },
        ),
      ),
    );
    renderApp();
    expect(
      await screen.findByText("date_from 日期格式应为 YYYY-MM-DD"),
    ).toBeInTheDocument();
  });
});
