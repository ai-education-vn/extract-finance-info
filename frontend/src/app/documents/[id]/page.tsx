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
            console.error("Failed to fetch extraction result", e);
          }
        }
      } catch (err) {
        console.error("Failed to load document", err);
        toast.error("Failed to load document");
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
    return <div className="p-6">Invalid document id</div>;
  }

  const handleStartProcessing = async () => {
    if (!id) return;
    setLoadingProcess(true);
    const to = toast.loading("Starting processing...");
    try {
      await apiClient.processDocument(id);
      toast.success("Processing started", { id: to });
      // refresh status
      const resp = await apiClient.getDocumentStatus(id);
      setDoc(resp.data || null);
      setProgress(resp.progress || null);
    } catch (err) {
      console.error(err);
      toast.error("Failed to start processing", { id: to });
    } finally {
      setLoadingProcess(false);
    }
  };

  const handleStartExtract = async () => {
    if (!id) return;
    setLoadingExtract(true);
    const to = toast.loading("Starting extraction...");
    try {
      await apiClient.extractCamelData(id);
      toast.success("Extraction started", { id: to });
      const resp = await apiClient.getDocumentStatus(id);
      setDoc(resp.data || null);
      setProgress(resp.progress || null);
    } catch (err) {
      console.error(err);
      toast.error("Failed to start extraction", { id: to });
    } finally {
      setLoadingExtract(false);
    }
  };

  const handleLoadResults = async () => {
    if (!id) return;
    const to = toast.loading("Fetching results...");
    try {
      const r = await apiClient.getExtractionResult(id);
      setResult(r.data || null);
      toast.success("Results loaded", { id: to });
    } catch (err) {
      console.error(err);
      toast.error("Failed to fetch results", { id: to });
    }
  };

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">Document detail</h1>
        <div className="text-sm text-slate-500">{id}</div>
      </div>

      {loading && <div className="mb-4 text-sm text-slate-500">Loading...</div>}

      {doc && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <div>
                <div className="text-lg font-medium">{doc.filename}</div>
                <div className="text-xs text-slate-500">{doc.created_at}</div>
              </div>
              <div className="text-sm px-2 py-1 rounded-full bg-slate-100 text-slate-700">
                {doc.status}
              </div>
            </CardTitle>
          </CardHeader>

          <CardContent>
            {doc.total_pages && (
              <div className="mb-2">Pages: {doc.total_pages}</div>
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
                  {loadingProcess ? "Starting..." : "Start Processing"}
                </Button>
              )}

              {doc.status === "processed" && (
                <Button onClick={handleStartExtract} disabled={loadingExtract}>
                  {loadingExtract ? "Starting..." : "Extract CAMELS Data"}
                </Button>
              )}

              {doc.status === "completed" && (
                <Button variant="outline" onClick={handleLoadResults}>
                  View Results
                </Button>
              )}
            </div>

            {doc.error_message && (
              <div className="mt-3 text-sm text-red-600">
                Error: {doc.error_message}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {result && (
        <Card>
          <CardHeader>
            <CardTitle>Extraction Result</CardTitle>
          </CardHeader>
          <CardContent>
            <CamelResults result={result} />
          </CardContent>
        </Card>
      )}
    </div>
  );
}
