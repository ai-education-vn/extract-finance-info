"use client";
import React, { useState, useMemo } from "react";
import { Tabs, TabsContent } from "@/components/ui/tabs";
import { ExtractionResult } from "@/types/financial_data";
import { DataTable } from "./data-table";

interface FinancialDataTabsProps {
  result: ExtractionResult;
}

export function FinancialDataTabs({ result }: FinancialDataTabsProps) {
  const [activeTab, setActiveTab] = useState("balance-sheet");

  const hasBaselII =
    result.basel_ii_ratios && Object.keys(result.basel_ii_ratios).length > 0;

  const tabOptions = useMemo(() => {
    const base = [
      { value: "balance-sheet", label: "Bảng Cân đối" },
      { value: "liquidity", label: "Thanh khoản" },
      { value: "income", label: "Kết quả KD" },
      { value: "credit-risk", label: "Nợ xấu" },
    ];
    if (hasBaselII) {
      base.push({ value: "off-balance", label: "Ngoại bảng" });
      base.push({ value: "capital", label: "Cơ cấu vốn" });
    }
    return base;
  }, [hasBaselII]);

  const currentYear =
    result.metadata?.current_year ??
    result.extracted_data?.metadata?.current_year ??
    "Năm hiện tại";
  const previousYear =
    result.metadata?.previous_year ??
    result.extracted_data?.metadata?.previous_year ??
    "Năm trước";

  return (
    <div>
      <h3 className="text-lg font-semibold mb-4">Dữ liệu Tài chính Chi tiết</h3>
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        {/* Mobile: Dropdown select */}
        <div className="sm:hidden mb-4">
          <select
            value={activeTab}
            onChange={(e) => setActiveTab(e.target.value)}
            className="w-full px-3 py-2 text-sm border border-border rounded-md bg-background focus:outline-none focus:ring-2 focus:ring-ring focus:border-transparent"
          >
            {tabOptions.map((tab) => (
              <option key={tab.value} value={tab.value}>
                {tab.label}
              </option>
            ))}
          </select>
        </div>

        {/* Desktop/Tablet: Horizontal scrollable tabs */}
        <div className="hidden sm:block mb-4">
          <div className="border-b border-border">
            <div className="flex justify-center overflow-x-auto scrollbar-none">
              <div className="flex space-x-8 min-w-max px-1">
                {tabOptions.map((tab) => (
                  <button
                    key={tab.value}
                    onClick={() => setActiveTab(tab.value)}
                    className={`
                      whitespace-nowrap py-2 px-1 border-b-2 font-medium text-sm transition-colors
                      ${
                        activeTab === tab.value
                          ? "border-primary text-primary"
                          : "border-transparent text-muted-foreground hover:text-foreground hover:border-border"
                      }
                    `}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        <TabsContent value="balance-sheet" className="space-y-4">
          <DataTable
            data={result.extracted_data?.BCTC_COBAN}
            title="Bảng Cân đối Kế toán (BCTC Cơ bản)"
            currentYear={currentYear}
            previousYear={previousYear}
          />
        </TabsContent>

        <TabsContent value="liquidity" className="space-y-4">
          <DataTable
            data={result.extracted_data?.THANH_KHOAN}
            title="Các khoản mục Thanh khoản"
            currentYear={currentYear}
            previousYear={previousYear}
          />
        </TabsContent>

        <TabsContent value="income" className="space-y-4">
          <DataTable
            data={result.extracted_data?.KET_QUA_KD}
            title="Báo cáo Kết quả Kinh doanh"
            currentYear={currentYear}
            previousYear={previousYear}
          />
        </TabsContent>

        <TabsContent value="credit-risk" className="space-y-4">
          <DataTable
            data={result.extracted_data?.NO_XAU}
            title="Phân tích Nợ xấu và Rủi ro Tín dụng"
            currentYear={currentYear}
            previousYear={previousYear}
          />
        </TabsContent>

        {hasBaselII && (
          <>
            <TabsContent value="off-balance" className="space-y-4">
              <DataTable
                data={result.extracted_data?.OFF_BALANCE_SHEET}
                title="Tài sản Ngoại bảng"
                currentYear={currentYear}
                previousYear={previousYear}
              />
              <DataTable
                data={result.extracted_data?.CREDIT_RISK}
                title="Quản lý Rủi ro Tín dụng"
                currentYear={currentYear}
                previousYear={previousYear}
              />
            </TabsContent>

            <TabsContent value="capital" className="space-y-4">
              <DataTable
                data={result.extracted_data?.CAPITAL_STRUCTURE}
                title="Cơ cấu Vốn"
                currentYear={currentYear}
                previousYear={previousYear}
              />
              <DataTable
                data={result.extracted_data?.MARKET_RISK}
                title="Rủi ro Thị trường"
                currentYear={currentYear}
                previousYear={previousYear}
              />
              <DataTable
                data={result.extracted_data?.RISK_WEIGHTED_ASSETS}
                title="Tài sản có Rủi ro"
                currentYear={currentYear}
                previousYear={previousYear}
              />
            </TabsContent>
          </>
        )}
      </Tabs>
    </div>
  );
}
