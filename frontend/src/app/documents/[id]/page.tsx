"use client";

import React, { useEffect, useState, useRef } from "react";
import { useParams } from "next/navigation";
import { apiClient } from "@/services/api-client";
import { Document, ProgressInfo } from "@/types/document";
import { ExtractionResult } from "@/types/financial_data";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { FinancialResults } from "@/components/financial-data/financial-results";
import DocumentStatusBadge from "@/components/documents/document-status";
import { useWebSocket } from "@/hooks/use-websocket";
import { Wifi, WifiOff, RefreshCw } from "lucide-react";

const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws";

export default function DocumentDetailPage() {
  const params = useParams() as { id?: string };
  const id = params?.id;
  const [doc, setDoc] = useState<Document | null>(null);
  const [progress, setProgress] = useState<ProgressInfo | null>(null);
  const [result, setResult] = useState<ExtractionResult | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [loadingProcess, setLoadingProcess] = useState<boolean>(false);
  const [loadingExtract, setLoadingExtract] = useState<boolean>(false);

  // WebSocket connection: chỉ kết nối khi cần cập nhật tiến độ thời gian thực
  const shouldConnectWs =
    !!id &&
    !!doc &&
    ["processing", "extracting", "processed"].includes(doc.status);
  const wsUrl = shouldConnectWs ? `${WS_BASE_URL}/${id}` : null;
  const {
    isConnected,
    lastMessage,
    connectionAttempts,
    forceReconnect,
    requestProgress,
  } = useWebSocket(wsUrl);

  // Track processed messages để tránh duplicate
  const lastProcessedMessageRef = useRef<string>("");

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

    load();

    return () => {
      mounted = false;
    };
  }, [id]);

  // Handle WebSocket messages
  useEffect(() => {
    if (!lastMessage || !id) return;

    try {
      const parsed = JSON.parse(lastMessage);
      const messageKey = `${parsed.timestamp || Date.now()}-${parsed.type}-${
        parsed.document_id
      }`;

      if (lastProcessedMessageRef.current === messageKey) {
        return;
      }
      lastProcessedMessageRef.current = messageKey;

      // Update progress
      if (parsed.progress) {
        setProgress(parsed.progress);
      }

      // Update document status
      if (parsed.status) {
        setDoc((prev) => (prev ? { ...prev, status: parsed.status } : prev));

        // Show status updates (không spam extraction steps)
        if (
          parsed.type === "progress_update" ||
          parsed.type === "progress_restored"
        ) {
          const statusMessages: Record<string, string> = {
            processing: "Đang xử lý tài liệu",
            processed: "Đã xử lý xong",
            extracting: "Đang trích xuất dữ liệu",
            completed: "Hoàn thành",
            failed: "Thất bại",
          };

          const statusMsg = statusMessages[parsed.status];
          if (statusMsg) {
            // Chỉ hiện toast cho major status changes, không phải mỗi progress step
            const shouldShowToast =
              parsed.progress?.progress_percentage === 100 ||
              parsed.status === "completed" ||
              parsed.status === "failed" ||
              parsed.type === "progress_restored";

            if (shouldShowToast) {
              toast(statusMsg);
            }
          }
        }
      }

      // Auto-load results when completed
      if (parsed.status === "completed" && !result) {
        setTimeout(async () => {
          try {
            const r = await apiClient.getExtractionResult(id);
            setResult(r.data || null);
            toast.success("Trích xuất hoàn thành!");
          } catch (e) {
            console.error("Failed to load results:", e);
          }
        }, 1000);
      }
    } catch (error) {
      // Handle non-JSON messages
      console.debug("Non-JSON WebSocket message:", lastMessage);
    }
  }, [lastMessage, id, result]);

  // Request progress khi reconnect thành công
  useEffect(() => {
    if (
      isConnected &&
      id &&
      doc &&
      ["processing", "extracting"].includes(doc.status)
    ) {
      setTimeout(() => {
        requestProgress();
      }, 500);
    }
  }, [isConnected, id, doc?.status, requestProgress]);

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

  const handleResultUpdate = (updatedResult: ExtractionResult) => {
    setResult(updatedResult);
    toast.success("Chỉ số đã được cập nhật thành công");
  };

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">Chi tiết tài liệu</h1>
        <div className="flex items-center gap-2">
          <div className="text-sm text-slate-500">{id}</div>

          {/* WebSocket connection status */}
          {/* <div className="flex items-center gap-1">
            {isConnected ? (
              <Badge
                variant="outline"
                className="text-green-600 border-green-600"
              >
                <Wifi className="w-3 h-3 mr-1" />
                Connected
              </Badge>
            ) : (
              <Badge variant="outline" className="text-red-600 border-red-600">
                <WifiOff className="w-3 h-3 mr-1" />
                Disconnected
                {connectionAttempts > 0 && ` (${connectionAttempts})`}
              </Badge>
            )}

            {!isConnected && (
              <Button
                size="sm"
                variant="ghost"
                onClick={forceReconnect}
                className="h-6 px-2"
              >
                <RefreshCw className="w-3 h-3" />
              </Button>
            )}
          </div> */}
        </div>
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
                {progress.processing_time && (
                  <div className="text-xs text-slate-500 mt-1">
                    Thời gian xử lý: {Math.round(progress.processing_time)}s
                  </div>
                )}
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
            <FinancialResults result={result} onUpdate={handleResultUpdate} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}
