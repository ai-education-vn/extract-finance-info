"use client";
import React from "react";
import { Badge } from "@/components/ui/badge";
import { ExtractionResult } from "@/types/financial_data";

interface AnalysisTypeIndicatorProps {
  result: ExtractionResult;
}

export function AnalysisTypeIndicator({ result }: AnalysisTypeIndicatorProps) {
  const analysisTypes =
    result.analysis_types ||
    result.extracted_data?.metadata?.analysis_types ||
    [];

  const hasCAMEL =
    result.camel_ratios && Object.keys(result.camel_ratios).length > 0;
  const hasBaselII =
    result.basel_ii_ratios && Object.keys(result.basel_ii_ratios).length > 0;

  // If no analysis_types but we have ratios, infer the types
  const inferredTypes: string[] = [];
  if (hasCAMEL) inferredTypes.push("camel");
  if (hasBaselII) inferredTypes.push("basel_ii");

  const displayAnalysisTypes =
    analysisTypes.length > 0 ? analysisTypes : inferredTypes;

  if (displayAnalysisTypes.length === 0) return null;

  return (
    <div className="flex gap-2 mb-4">
      {displayAnalysisTypes.map((type) => (
        <Badge key={type} variant="outline" className="capitalize">
          {type === "camel" ? "CAMEL" : type === "basel_ii" ? "Basel II" : type}
        </Badge>
      ))}
    </div>
  );
}
