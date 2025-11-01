"use client";
import React from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ExtractionResult } from "@/types/financial_data";
import {
  formatPercentage,
  getRatioStatus,
  getCamelLabel,
} from "../utils/format-helpers";

interface RatiosOverviewProps {
  result: ExtractionResult;
}

export function RatiosOverview({ result }: RatiosOverviewProps) {
  const hasCAMEL =
    result.camel_ratios && Object.keys(result.camel_ratios).length > 0;
  const hasBaselII =
    result.basel_ii_ratios && Object.keys(result.basel_ii_ratios).length > 0;

  return (
    <>
      {/* CAMELS Ratios */}
      {hasCAMEL && (
        <div>
          <h3 className="text-lg font-semibold mb-4">Chỉ số CAMEL</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {Object.entries(result.camel_ratios || {}).map(([key, value]) => {
              const variant = getRatioStatus(key, value as number);
              return (
                <Card key={key}>
                  <CardContent className="p-4">
                    <div className="text-center">
                      <p className="text-sm text-muted-foreground mb-2">
                        {getCamelLabel(key)}
                      </p>
                      <p className="text-2xl font-bold mb-2">
                        {formatPercentage(value as number)}
                      </p>
                      {variant === "secondary" ? (
                        <Badge className="bg-emerald-600 text-white">Tốt</Badge>
                      ) : variant === "default" ? (
                        <Badge className="bg-yellow-400 text-white">
                          Cảnh báo
                        </Badge>
                      ) : (
                        <Badge variant={variant}>Kém</Badge>
                      )}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      )}

      {/* Basel II Ratios */}
      {hasBaselII && (
        <div>
          <h3 className="text-lg font-semibold mb-4">
            Chỉ số Basel II - Quản lý Rủi ro Tín dụng
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {Object.entries(result.basel_ii_ratios || {}).map(
              ([key, value]) => {
                const variant = getRatioStatus(key, value as number);
                return (
                  <Card key={key}>
                    <CardContent className="p-4">
                      <div className="text-center">
                        <p className="text-sm text-muted-foreground mb-2">
                          {getCamelLabel(key)}
                        </p>
                        <p className="text-2xl font-bold mb-2">
                          {formatPercentage(value as number)}
                        </p>
                        {variant === "secondary" ? (
                          <Badge className="bg-emerald-600 text-white">
                            Tốt
                          </Badge>
                        ) : variant === "default" ? (
                          <Badge className="bg-yellow-400 text-white">
                            Cảnh báo
                          </Badge>
                        ) : (
                          <Badge variant={variant}>Kém</Badge>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                );
              }
            )}
          </div>
        </div>
      )}
    </>
  );
}
