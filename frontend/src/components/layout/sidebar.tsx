"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Home, FileText as FileIcon } from "lucide-react";
import {
  SidebarProvider,
  Sidebar,
  SidebarContent,
  SidebarHeader,
  SidebarFooter,
  SidebarMenu,
  SidebarMenuItem,
  SidebarInset,
  SidebarTrigger,
} from "@/components/ui/sidebar";

/**
 * Improved visual styles:
 * - border-right + subtle shadow for contrast
 * - darker text (text-gray-800)
 * - clearer active and hover states
 * - icons for menu items
 */

export default function AppSidebarLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname() || "/";

  const menu = [
    { href: "/", label: "Home", icon: <Home className="w-4 h-4" /> },
    {
      href: "/documents",
      label: "Documents",
      icon: <FileIcon className="w-4 h-4" />,
    },
  ];

  return (
    <SidebarProvider defaultOpen={true}>
      <div className="flex w-full min-h-screen">
        <Sidebar
          side="left"
          variant="sidebar"
          collapsible="icon"
          className="bg-white w-[var(--sidebar-width)] flex-shrink-0 border-r border-slate-200 shadow-sm"
        >
          <SidebarHeader className="flex items-center justify-between px-3 py-3">
            <div className="flex items-center gap-3">
              <div className="rounded-md bg-indigo-600 text-white w-10 h-10 flex items-center justify-center font-bold">
                C
              </div>
              <div>
                <div className="text-base font-semibold text-gray-800">
                  CAMELS
                </div>
                <div className="text-xs text-slate-500">
                  Financial extractor
                </div>
              </div>
            </div>

            <div className="pr-2">
              <SidebarTrigger className="text-slate-500" />
            </div>
          </SidebarHeader>

          <SidebarContent className="px-2 pt-2">
            <nav className="space-y-1" aria-label="Main navigation">
              {menu.map((item) => {
                const active =
                  pathname === item.href ||
                  (item.href !== "/" && pathname.startsWith(item.href));
                return (
                  <SidebarMenuItem key={item.href}>
                    <Link
                      href={item.href}
                      className={
                        "flex items-center gap-3 w-full text-left px-3 py-2 rounded-md transition-colors " +
                        (active
                          ? "bg-indigo-50 text-indigo-700 font-semibold ring-1 ring-indigo-100"
                          : "text-gray-700 hover:bg-slate-50 hover:text-gray-900")
                      }
                    >
                      <span className="text-slate-400">{item.icon}</span>
                      <span className="text-sm">{item.label}</span>
                    </Link>
                  </SidebarMenuItem>
                );
              })}
            </nav>
          </SidebarContent>

          <SidebarFooter className="mt-auto px-3 py-4">
            <div className="text-xs text-slate-500">
              v1.0 • <span className="text-slate-400">local</span>
            </div>
          </SidebarFooter>
        </Sidebar>

        <SidebarInset className="flex-1 bg-slate-50 min-h-screen min-w-0 overflow-auto">
          <div className="w-full">{children}</div>
        </SidebarInset>
      </div>
    </SidebarProvider>
  );
}
