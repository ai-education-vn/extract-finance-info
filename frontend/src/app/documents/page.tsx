"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiClient } from "@/services/api-client";
import { Document } from "@/types/document";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "sonner";
import DocumentStatusBadge from "@/components/documents/document-status";
import { Progress } from "@/components/ui/progress";

export default function DocumentsPage() {
  const [docs, setDocs] = useState<Document[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [sortBy, setSortBy] = useState<string>("created_at");
  const [order, setOrder] = useState<string>("desc");
  const [orgFilter, setOrgFilter] = useState<string>("");

  const loadDocuments = async () => {
    setLoading(true);
    try {
      const resp = await apiClient.listDocuments(
        sortBy,
        order,
        orgFilter || undefined
      );
      setDocs(resp.data || []);
    } catch (err) {
      console.error("Failed to load documents", err);
      toast.error("Tải danh sách tài liệu thất bại");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocuments();
  }, [sortBy, order, orgFilter]);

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
      {/* Responsive controls: stack on mobile, inline on sm+ */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-6 gap-4">
        <h1 className="text-2xl font-semibold">Tài liệu</h1>
        <div className="flex flex-col sm:flex-row sm:items-center gap-4 w-full sm:w-auto">
          <div className="flex items-center gap-2 w-full sm:w-auto">
            <label className="text-sm">Sắp xếp:</label>
            <Select value={sortBy} onValueChange={setSortBy}>
              <SelectTrigger className="w-full sm:w-40">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="created_at">Ngày tạo</SelectItem>
                <SelectItem value="filename">Tên file</SelectItem>
                <SelectItem value="credit_rating">Hạng tín dụng</SelectItem>
                <SelectItem value="organization_name">Tổ chức</SelectItem>
                <SelectItem value="status">Trạng thái</SelectItem>
              </SelectContent>
            </Select>
            <Select value={order} onValueChange={setOrder}>
              <SelectTrigger className="w-full sm:w-32">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="asc">Tăng dần</SelectItem>
                <SelectItem value="desc">Giảm dần</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="w-full sm:w-auto">
            <Input
              placeholder="Lọc theo tổ chức..."
              value={orgFilter}
              onChange={(e) => setOrgFilter(e.target.value)}
              className="w-full sm:w-48"
            />
          </div>

          <div className="text-sm text-slate-500 w-full sm:w-auto text-right sm:text-left">
            {formatCount(docs.length)}
          </div>
        </div>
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
                    {doc.organization_name && (
                      <div className="text-sm text-blue-600 font-medium">
                        {doc.organization_name}
                      </div>
                    )}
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
                  <div className="flex items-center gap-4">
                    {(doc.status === "processing" ||
                      doc.status === "extracting") && (
                      <div className="w-48">
                        <Progress value={20} />{" "}
                      </div>
                    )}
                    {doc.credit_rating && (
                      <div className="text-sm font-medium text-muted-foreground">
                        Hạng:{" "}
                        <span className="font-semibold ml-1">
                          {doc.credit_rating}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
