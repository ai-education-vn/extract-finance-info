"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiClient } from "@/services/api-client";
import { Document } from "@/types/document";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { toast } from "sonner";
import DocumentStatusBadge from "@/components/documents/document-status";

export default function DocumentsPage() {
  const [docs, setDocs] = useState<Document[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  useEffect(() => {
    let mounted = true;
    const load = async () => {
      setLoading(true);
      try {
        const resp = await apiClient.listDocuments();
        if (!mounted) return;
        setDocs(resp.data || []);
      } catch (err) {
        console.error("Failed to load documents", err);
        toast.error("Tải danh sách tài liệu thất bại");
      } finally {
        if (mounted) setLoading(false);
      }
    };
    void load();
    return () => {
      mounted = false;
    };
  }, []);

  const formatCount = (n: number) => `${n} mục`;

  const statusLabel = (status?: string) => {
    switch (status) {
      case "uploaded":
        return "Đã tải lên";
      case "processing":
        return "Đang xử lý";
      case "processed":
        return "Đã xử lý";
      case "extracting":
        return "Đang trích xuất";
      case "completed":
        return "Hoàn thành";
      case "failed":
        return "Thất bại";
      default:
        return status ?? "";
    }
  };

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-semibold">Tài liệu</h1>
        <div className="text-sm text-slate-500">{formatCount(docs.length)}</div>
      </div>

      {loading && (
        <div className="mb-4 text-sm text-slate-500">Đang tải...</div>
      )}

      <div className="space-y-3">
        {docs.length === 0 && !loading && (
          <Card>
            <CardContent>
              <div className="text-sm text-slate-600">
                Chưa có tài liệu nào được tải lên.
              </div>
            </CardContent>
          </Card>
        )}

        {docs.map((doc) => (
          <Link key={doc.id} href={`/documents/${doc.id}`} className="block">
            <Card className="hover:shadow-md transition-shadow">
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <div>
                    <div className="text-lg font-medium">{doc.filename}</div>
                    <div className="text-xs text-slate-500">
                      {doc.created_at
                        ? new Date(doc.created_at).toLocaleString()
                        : ""}
                    </div>
                  </div>
                  <DocumentStatusBadge status={doc.status} />
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between">
                  <div className="text-sm text-slate-500">
                    {doc.total_pages ? `Số trang: ${doc.total_pages} • ` : ""}
                    {new Date(doc.created_at).toLocaleString()}
                  </div>
                  {(doc.status === "processing" ||
                    doc.status === "extracting") && (
                    <div className="w-48">
                      <Progress value={20} />{" "}
                      {/* placeholder: backend có thể cung cấp tiến trình chi tiết */}
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
