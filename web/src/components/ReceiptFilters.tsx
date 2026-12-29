import type { ReceiptFilters as Filters } from "../types";
import { REIMBURSERS, STATUS_OPTIONS } from "../labels";

interface Props {
  value: Filters;
  onChange: (next: Filters) => void;
}

/**
 * 上传失败提示文案的统一出口（413 / 422）。
 * 界面层只负责展示，服务端仍必须独立执行 50MB 限制。
 */
export function describeUploadError(
  status: number,
  detailCode?: string,
  detailMessage?: string,
): string {
  if (status === 413 || detailCode === "file_too_large") {
    return "文件超过 50MB 上限，未保存";
  }
  if (
    status === 422 &&
    (detailCode === "empty_file" ||
      detailCode === "invalid_filename" ||
      (detailMessage ?? "").includes("为空"))
  ) {
    return detailCode === "invalid_filename"
      ? "缺少文件名，无法上传"
      : "文件为空，无法上传";
  }
  if (detailMessage) {
    return detailMessage;
  }
  return "上传失败，请重试";
}

export function ReceiptFilters({ value, onChange }: Props) {
  return (
    <form className="filters" onSubmit={(event) => event.preventDefault()}>
      <label>
        关键字
        <input
          aria-label="关键字"
          type="search"
          placeholder="搜索编号、标题或备注"
          value={value.q}
          onChange={(event) => onChange({ ...value, q: event.target.value })}
        />
      </label>
      <label>
        状态
        <select
          aria-label="状态"
          value={value.status}
          onChange={(event) =>
            onChange({ ...value, status: event.target.value })
          }
        >
          <option value="">全部状态</option>
          {STATUS_OPTIONS.map(([code, label]) => (
            <option key={code} value={code}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <label>
        负责人
        <select
          aria-label="负责人"
          value={value.reimburserId}
          onChange={(event) =>
            onChange({ ...value, reimburserId: event.target.value })
          }
        >
          <option value="">全部负责人</option>
          {REIMBURSERS.map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <label>
        开始日期
        <input
          aria-label="开始日期"
          type="date"
          value={value.dateFrom}
          onChange={(event) =>
            onChange({ ...value, dateFrom: event.target.value })
          }
        />
      </label>
      <label>
        结束日期
        <input
          aria-label="结束日期"
          type="date"
          value={value.dateTo}
          onChange={(event) =>
            onChange({ ...value, dateTo: event.target.value })
          }
        />
      </label>
      <p className="filter-hint">
        日期为闭区间（含起止当天）；单个附件不超过 50MB，空文件不可上传。
      </p>
    </form>
  );
}
