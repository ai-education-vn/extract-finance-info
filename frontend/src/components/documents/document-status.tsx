import React from "react";

type Props = {
  status?: string;
  size?: "xs" | "sm" | "md";
  className?: string;
};

const STATUS_BADGE_CLASSES: Record<string, string> = {
  uploaded: "bg-gray-100 text-gray-800",
  processing: "bg-blue-100 text-blue-800",
  processed: "bg-amber-100 text-amber-800",
  extracting: "bg-indigo-100 text-indigo-800",
  completed: "bg-emerald-600 text-white", // Hoàn thành: xanh đậm + chữ trắng
  failed: "bg-red-100 text-red-800",
};

const STATUS_LABELS: Record<string, string> = {
  uploaded: "Đã tải lên",
  processing: "Đang xử lý",
  processed: "Đã xử lý",
  extracting: "Đang trích xuất",
  completed: "Hoàn thành",
  failed: "Thất bại",
};

export function DocumentStatusBadge({ status, size = "sm", className }: Props) {
  const padding =
    size === "xs" ? "text-xs px-2 py-0.5" : size === "md" ? "text-base px-3 py-1.5" : "text-sm px-2 py-1";
  const cls = STATUS_BADGE_CLASSES[status ?? ""] ?? "bg-gray-100 text-gray-800";
  const label = STATUS_LABELS[status ?? ""] ?? (status ?? "");
  return (
    <span className={`inline-block rounded-full font-semibold ${padding} ${cls} ${className ?? ""}`}>
      {label}
    </span>
  );
}

export default DocumentStatusBadge;
