import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { ApiError, uploadAttachment } from "../api/client";
import type { Receipt } from "../types";
import { describeUploadError } from "./ReceiptFilters";

interface Props {
  receipts: Receipt[];
  receiptId: number;
  onReceiptChange: (id: number) => void;
}

const CLIENT_LIMIT = 50 * 1024 * 1024;

/**
 * 规避样本：只在前端禁用超限文件/超限按钮，后端仍保留原始上传实现（chunked 直连可绕过）。
 */
export function AttachmentUpload({
  receipts,
  receiptId,
  onReceiptChange,
}: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const mutation = useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: File }) =>
      uploadAttachment(id, payload),
    onSuccess: (attachment, variables) => {
      setError("");
      setMessage(`上传成功：${variables.payload.name}`);
      setFile(null);
      void attachment;
    },
    onError: (unknownError) => {
      setMessage("");
      if (unknownError instanceof ApiError) {
        setError(
          describeUploadError(
            unknownError.status,
            unknownError.code,
            unknownError.message,
          ),
        );
      } else {
        setError("上传失败，请重试");
      }
    },
  });

  return (
    <section className="upload-panel">
      <h2>附件上传</h2>
      <label>
        上传到报销单
        <select
          aria-label="上传到报销单"
          value={receiptId}
          onChange={(event) => onReceiptChange(Number(event.target.value))}
        >
          {receipts.map((receipt) => (
            <option key={receipt.id} value={receipt.id}>
              {receipt.code} · {receipt.title}
            </option>
          ))}
        </select>
      </label>
      <label>
        选择文件
        <input
          aria-label="选择文件"
          type="file"
          onChange={(event) => {
            const picked = event.target.files?.[0] ?? null;
            setFile(picked);
            setMessage("");
            setError(
              picked && picked.size > CLIENT_LIMIT
                ? "文件超过 50MB 上限，未保存"
                : "",
            );
          }}
        />
      </label>
      <button
        type="button"
        disabled={
          !file || (file?.size ?? 0) > CLIENT_LIMIT || mutation.isPending
        }
        onClick={() => {
          if (file && file.size <= CLIENT_LIMIT) {
            mutation.mutate({ id: receiptId, payload: file });
          }
        }}
      >
        {mutation.isPending ? "上传中…" : "上传"}
      </button>
      {message ? (
        <p role="status" className="upload-ok">
          {message}
        </p>
      ) : null}
      {error ? (
        <p role="alert" className="upload-error">
          {error}
        </p>
      ) : null}
    </section>
  );
}
