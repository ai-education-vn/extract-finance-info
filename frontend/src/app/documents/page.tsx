"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiClient } from "@/services/api-client";
import { Document } from "@/types/document";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { toast } from "sonner";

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
        toast.error("Failed to load documents");
      } finally {
        if (mounted) setLoading(false);
      }
    };
    void load();
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-semibold">Documents</h1>
        <div className="text-sm text-slate-500">{docs.length} item(s)</div>
      </div>

      {loading && <div className="mb-4 text-sm text-slate-500">Loading...</div>}

      <div className="space-y-3">
        {docs.length === 0 && !loading && (
          <Card>
            <CardContent>
              <div className="text-sm text-slate-600">
                No documents uploaded yet.
              </div>
            </CardContent>
          </Card>
        )}

        {docs.map((d) => (
          <Link key={d.id} href={`/documents/${d.id}`} className="block">
            <Card className="hover:shadow-md transition-shadow">
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span className="truncate">{d.filename}</span>
                  <span className="text-xs px-2 py-1 rounded-full bg-slate-100 text-slate-700">
                    {d.status}
                  </span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between">
                  <div className="text-sm text-slate-500">
                    {d.total_pages ? `${d.total_pages} pages • ` : ""}
                    {new Date(d.created_at).toLocaleString()}
                  </div>
                  {/* optional small progress indicator if processing/extracting */}
                  {(d.status === "processing" || d.status === "extracting") && (
                    <div className="w-48">
                      <Progress value={20} />{" "}
                      {/* placeholder: backend may provide progress on details */}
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
