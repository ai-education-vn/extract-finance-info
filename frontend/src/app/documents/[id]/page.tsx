"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { apiClient } from "@/services/api-client";
import { Document, ProgressInfo } from "@/types/document";
import { ExtractionResult } from "@/types/camel";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { CamelResults } from "@/components/camel/camel-results";
import DocumentStatusBadge from "@/components/documents/document-status";

export default function DocumentDetailPage() {
  const params = useParams() as { id?: string };
  const id = params?.id;
  const [doc, setDoc] = useState<Document | null>(null);
  const [progress, setProgress] = useState<ProgressInfo | null>(null);
  const [result, setResult] = useState<ExtractionResult | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [loadingProcess, setLoadingProcess] = useState<boolean>(false);
  const [loadingExtract, setLoadingExtract] = useState<boolean>(false);

  useEffect(() => {
    if (!id) return;
    let mounted = true;
    const load = async () => {
      setLoading(true);
      try {
        const resp = await apiClient.getDocumentStatus(id);
        if (!mounted) return;
        setDoc(resp.data || null);
        setProgress(resp.progress || null);

        if (resp.data?.status === "completed") {
          try {
            const r = await apiClient.getExtractionResult(id);
            if (!mounted) return;
            setResult(r.data || null);
          } catch (e) {
            console.error("Không thể tải kết quả trích xuất", e);
          }
        }
      } catch (err) {
        console.error("Tải thông tin tài liệu thất bại", err);
        toast.error("Tải thông tin tài liệu thất bại");
      } finally {
        if (mounted) setLoading(false);
      }
    };
    void load();
    return () => {
      mounted = false;
    };
  }, [id]);

  if (!id) {
    return <div className="p-6">ID tài liệu không hợp lệ</div>;
  }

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

  const handleStartProcessing = async () => {
    if (!id) return;
    setLoadingProcess(true);
    const to = toast.loading("Bắt đầu xử lý...");
    try {
      await apiClient.processDocument(id);
      toast.success("Đã khởi tạo xử lý", { id: to });
      // làm mới trạng thái
      const resp = await apiClient.getDocumentStatus(id);
      setDoc(resp.data || null);
      setProgress(resp.progress || null);
    } catch (err) {
      console.error(err);
      toast.error("Khởi tạo xử lý thất bại", { id: to });
    } finally {
      setLoadingProcess(false);
    }
  };

  const handleStartExtract = async () => {
    if (!id) return;
    setLoadingExtract(true);
    const to = toast.loading("Bắt đầu trích xuất...");
    try {
      // Sử dụng comprehensive extraction thay vì chỉ CAMEL
      await apiClient.extractComprehensiveData(id);
      toast.success("Đã khởi tạo trích xuất toàn diện", { id: to });
      const resp = await apiClient.getDocumentStatus(id);
      setDoc(resp.data || null);
      setProgress(resp.progress || null);
    } catch (err) {
      console.error(err);
      toast.error("Khởi tạo trích xuất thất bại", { id: to });
    } finally {
      setLoadingExtract(false);
    }
  };

  const handleLoadResults = async () => {
    if (!id) return;
    const to = toast.loading("Đang tải kết quả...");
    try {
      const r = await apiClient.getExtractionResult(id);
      setResult(r.data || null);
      toast.success("Đã tải kết quả", { id: to });
    } catch (err) {
      console.error(err);
      toast.error("Tải kết quả thất bại", { id: to });
    }
  };

  // Handle result update from RecalculateRatios component
  const handleResultUpdate = (updatedResult: ExtractionResult) => {
    setResult(updatedResult);
    toast.success("Chỉ số đã được cập nhật thành công");
  };

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">Chi tiết tài liệu</h1>
        <div className="text-sm text-slate-500">{id}</div>
      </div>

      {loading && (
        <div className="mb-4 text-sm text-slate-500">Đang tải...</div>
      )}

      {doc && (
        <Card className="mb-6">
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
              <DocumentStatusBadge status={doc.status} size="xs" />
            </CardTitle>
          </CardHeader>

          <CardContent>
            {doc.total_pages && (
              <div className="mb-2">Số trang: {doc.total_pages}</div>
            )}

            {progress && (
              <div className="mb-4">
                <div className="flex justify-between text-sm mb-1">
                  <span>{progress.current_step}</span>
                  <span>{progress.progress_percentage ?? 0}%</span>
                </div>
                <Progress value={progress.progress_percentage ?? 0} />
              </div>
            )}

            <div className="flex gap-2">
              {doc.status === "uploaded" && (
                <Button
                  onClick={handleStartProcessing}
                  disabled={loadingProcess}
                >
                  {loadingProcess ? "Đang khởi tạo..." : "Bắt đầu xử lý"}
                </Button>
              )}

              {doc.status === "processed" && (
                <Button onClick={handleStartExtract} disabled={loadingExtract}>
                  {loadingExtract
                    ? "Đang khởi tạo..."
                    : "Trích xuất Dữ liệu (CAMEL + Basel II)"}
                </Button>
              )}

              {doc.status === "completed" && (
                <Button variant="outline" onClick={handleLoadResults}>
                  Xem kết quả
                </Button>
              )}
            </div>

            {doc.error_message && (
              <div className="mt-3 text-sm text-red-600">
                Lỗi: {doc.error_message}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {result && (
        <Card>
          <CardHeader>
            <CardTitle>Kết quả trích xuất</CardTitle>
          </CardHeader>
          <CardContent>
            {/* Pass onUpdate callback to enable recalculation */}
            <CamelResults result={result} onUpdate={handleResultUpdate} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}
