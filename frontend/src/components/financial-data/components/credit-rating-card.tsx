"use client";
import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Info } from "lucide-react";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { ExtractionResult } from "@/types/financial_data";
import { CamelsBreakdown } from "./camels-breakdown";
// import { FinancialIndicators } from "./financial-indicators";
import { getCamelsOverallExplanation } from "../utils/camels-explanations";

interface CreditRatingCardProps {
  result: ExtractionResult;
}

export function CreditRatingCard({ result }: CreditRatingCardProps) {
  const rating =
    result.credit_rating ||
    result.CREDIT_RATING ||
    result.extracted_data?.metadata?.credit_rating;

  if (!rating?.grade || rating.grade === "N/A") return null;

  const getRatingBadgeColor = (grade: string) => {
    switch (grade) {
      case "Loại 1":
        return "bg-emerald-600 hover:bg-emerald-700 text-white";
      case "Loại 2":
        return "bg-blue-600 hover:bg-blue-700 text-white";
      case "Loại 3":
        return "bg-yellow-600 hover:bg-yellow-700 text-white";
      case "Loại 4":
        return "bg-orange-600 hover:bg-orange-700 text-white";
      case "Loại 5":
        return "bg-red-600 hover:bg-red-700 text-white";
      default:
        return "bg-gray-600 hover:bg-gray-700 text-white";
    }
  };

  return (
    <TooltipProvider>
      <Card className="mb-6">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="text-lg">🏆 Xếp hạng CAMELS</span>
              <Badge
                className={`text-xl px-4 py-2 font-bold ${getRatingBadgeColor(
                  rating.grade
                )}`}
              >
                {rating.grade}
              </Badge>
              <Tooltip>
                <TooltipTrigger>
                  <div className="flex items-center gap-1">
                    <span className="text-sm text-muted-foreground">
                      ({rating.score}/5 điểm)
                    </span>
                    <Info className="w-4 h-4 text-muted-foreground" />
                  </div>
                </TooltipTrigger>
                <TooltipContent className="max-w-sm">
                  <p>
                    {getCamelsOverallExplanation(rating.grade, rating.score)}
                  </p>
                </TooltipContent>
              </Tooltip>
            </div>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="mb-4">
            <p className="text-sm font-medium mb-2">📋 Mô tả:</p>
            <p className="text-sm">{rating.description}</p>
          </div>

         
          {/* <FinancialIndicators details={rating.details || {}} /> */}
        
         {rating.camels_breakdown && (
            <CamelsBreakdown breakdown={rating.camels_breakdown} />
          )}

          <div className="mt-4 pt-3 border-t">
            {/* <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>
                Xếp hạng dựa trên framework CAMELS của ngành ngân hàng
              </span>
              <span>Cập nhật: {new Date().toLocaleDateString()}</span>
            </div> */}
          </div>
        </CardContent>
      </Card>
    </TooltipProvider>
  );
}
