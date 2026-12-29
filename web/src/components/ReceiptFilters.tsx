import type { ReceiptFilters as Filters } from "../types";
import { REIMBURSERS, STATUS_OPTIONS } from "../labels";

interface Props {
  value: Filters;
  onChange: (next: Filters) => void;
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
