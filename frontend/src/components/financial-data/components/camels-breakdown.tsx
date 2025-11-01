"use client";
import React from "react";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { getCamelsComponentExplanation } from "../utils/camels-explanations";

interface CamelsBreakdownProps {
  breakdown: {
    C_Capital: number;
    A_Asset: number;
    M_Management: number;
    E_Earnings: number;
    L_Liquidity: number;
    S_Sensitivity: number;
  };
}

export function CamelsBreakdown({ breakdown }: CamelsBreakdownProps) {
  const getScoreColor = (score: number) => {
    if (score <= 2) return "text-green-600 bg-green-50 border-green-200";
    if (score <= 3) return "text-yellow-600 bg-yellow-50 border-yellow-200";
    return "text-red-600 bg-red-50 border-red-200";
  };

  const componentNames: Record<string, string> = {
    C_Capital: "C - Vốn",
    A_Asset: "A - Tài sản",
    M_Management: "M - Quản lý",
    E_Earnings: "E - Thu nhập",
    L_Liquidity: "L - Thanh khoản",
    S_Sensitivity: "S - Nhạy cảm RR",
  };

  return (
    <div className="mb-6">
      <h4 className="text-sm font-medium mb-3">🎯 Phân tích CAMELS:</h4>
      <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
        {Object.entries(breakdown).map(([component, score]) => (
          <Tooltip key={component}>
            <TooltipTrigger asChild>
              <div
                className={`p-3 rounded-lg text-center cursor-help border transition-colors hover:shadow-sm ${getScoreColor(
                  score
                )}`}
              >
                <div className="text-xs font-medium mb-1">
                  {componentNames[component] || component}
                </div>
                <div className="text-lg font-bold">{score}</div>
              </div>
            </TooltipTrigger>
            <TooltipContent className="max-w-xs">
              <p>{getCamelsComponentExplanation(component, score)}</p>
            </TooltipContent>
          </Tooltip>
        ))}
      </div>
    </div>
  );
}
