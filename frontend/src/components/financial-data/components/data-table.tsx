"use client";
import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  formatFinancialNumber,
  getFinancialLabel,
} from "../utils/format-helpers";

interface DataTableProps {
  data: Record<string, number | null | undefined> | undefined;
  title: string;
  currentYear: string | number;
  previousYear: string | number;
}

export function DataTable({
  data,
  title,
  currentYear,
  previousYear,
}: DataTableProps) {
  if (!data) return null;

  const pairs: Record<string, { current?: number; previous?: number }> = {};

  Object.entries(data).forEach(([key, value]) => {
    if (key.endsWith("_current")) {
      const baseKey = key.replace("_current", "");
      pairs[baseKey] = pairs[baseKey] || {};
      pairs[baseKey].current = value as number;
    } else if (key.endsWith("_previous")) {
      const baseKey = key.replace("_previous", "");
      pairs[baseKey] = pairs[baseKey] || {};
      pairs[baseKey].previous = value as number;
    } else {
      pairs[key] = pairs[key] || {};
      pairs[key].current = value as number;
    }
  });

  // Filter out empty pairs
  const validPairs = Object.entries(pairs).filter(
    ([_, values]) =>
      values.current !== undefined || values.previous !== undefined
  );

  if (validPairs.length === 0) return null;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex justify-between items-center">
          <span>{title}</span>
          <span className="text-sm font-normal text-muted-foreground">
            Đơn vị: Triệu đồng
          </span>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b">
                <th className="text-left py-2 font-medium">Chỉ tiêu</th>
                <th className="text-right py-2 font-medium">{currentYear}</th>
                <th className="text-right py-2 font-medium">{previousYear}</th>
                <th className="text-right py-2 font-medium">Thay đổi</th>
              </tr>
            </thead>
            <tbody>
              {validPairs.map(([key, values]) => {
                const current = values.current ?? 0;
                const previous = values.previous ?? 0;
                const change = current - previous;
                const changePercent =
                  previous !== 0 ? (change / previous) * 100 : 0;

                return (
                  <tr key={key} className="border-b hover:bg-muted/50">
                    <td className="py-2 pr-4">{getFinancialLabel(key)}</td>
                    <td className="text-right font-mono py-2">
                      {formatFinancialNumber(current)}
                    </td>
                    <td className="text-right font-mono py-2 text-muted-foreground">
                      {formatFinancialNumber(previous)}
                    </td>
                    <td
                      className={`text-right font-mono py-2 ${
                        change > 0
                          ? "text-green-600"
                          : change < 0
                          ? "text-red-600"
                          : "text-gray-600"
                      }`}
                    >
                      {change > 0 ? "+" : ""}
                      {formatFinancialNumber(change)}
                      <br />
                      <span className="text-xs">
                        ({changePercent > 0 ? "+" : ""}
                        {changePercent.toFixed(1)}%)
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}
