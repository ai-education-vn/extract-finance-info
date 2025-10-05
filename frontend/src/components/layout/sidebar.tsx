"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Home, FileText as FileIcon, Menu } from "lucide-react";
import {
  SidebarProvider,
  Sidebar,
  SidebarContent,
  SidebarHeader,
  SidebarFooter,
  SidebarMenu,
  SidebarMenuItem,
  SidebarMenuButton,
  SidebarInset,
  SidebarTrigger,
} from "@/components/ui/sidebar";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";

/**
 * Responsive sidebar layout:
 * - Desktop: fixed + icon-collapse
 * - Mobile: sheet/drawer
 * - Uses ui/sidebar components (no custom shadowing)
 */

export default function AppSidebarLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname() || "/";
  const [mobileOpen, setMobileOpen] = React.useState(false);

  const menu = [
    { href: "/", label: "Trang chủ", icon: <Home className="w-5 h-5" /> },
    {
      href: "/documents",
      label: "Tài liệu",
      icon: <FileIcon className="w-5 h-5" />,
    },
  ];

  return (
    <SidebarProvider defaultOpen={true}>
      <div className="flex w-full min-h-screen bg-slate-50">
        {/* Desktop Sidebar */}
        <div className="hidden lg:block">
          <Sidebar
            side="left"
            variant="sidebar"
            collapsible="icon"
            className="bg-white flex-shrink-0 border-r border-slate-200/80 shadow-sm transition-all duration-300 ease-in-out"
            // width handled by ui/sidebar via CSS variables / data-state
          >
            <SidebarHeader className="flex items-center justify-between px-3 py-4 border-b border-slate-100">
              <div className="flex items-center gap-3 group-data-[state=collapsed]:justify-center">
                <div className="rounded-lg bg-gradient-to-br from-indigo-600 to-indigo-700 text-white w-10 h-10 flex items-center justify-center font-bold shadow-md">
                  C
                </div>
                <div className="group-data-[state=collapsed]:hidden">
                  <div className="text-base font-semibold text-gray-800">
                    CAMELS
                  </div>
                  <div className="text-xs text-slate-500">
                    Trích xuất tài chính
                  </div>
                </div>
              </div>

              <div className="hidden lg:block">
                <SidebarTrigger className="text-slate-500 hover:text-slate-700 hover:bg-slate-100 p-1.5 rounded-md transition-colors" />
              </div>
            </SidebarHeader>

            <SidebarContent className="px-2 py-4">
              <SidebarMenu>
                {menu.map((item) => {
                  const active =
                    pathname === item.href ||
                    (item.href !== "/" && pathname.startsWith(item.href));

                  return (
                    <SidebarMenuItem key={item.href}>
                      <SidebarMenuButton
                        asChild
                        isActive={active}
                        className={
                          active ? "data-[active=true]:bg-indigo-50" : ""
                        }
                      >
                        <Link
                          href={item.href}
                          onClick={() => setMobileOpen(false)}
                          className="flex items-center gap-3 w-full px-3 py-2.5 rounded-md transition-colors"
                        >
                          <span
                            className={
                              active ? "text-indigo-600" : "text-slate-400"
                            }
                          >
                            {item.icon}
                          </span>
                          <span className="text-sm group-data-[state=collapsed]:hidden">
                            {item.label}
                          </span>
                        </Link>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  );
                })}
              </SidebarMenu>
            </SidebarContent>

            <SidebarFooter className="mt-auto px-3 py-4 border-t border-slate-100">
              <div className="text-xs text-slate-500 group-data-[state=collapsed]:hidden">
                v1.0 • <span className="text-slate-400">Hệ thống nội bộ</span>
              </div>
            </SidebarFooter>
          </Sidebar>
        </div>

        {/* Mobile / Tablet Drawer */}
        <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
          <SheetContent
            side="left"
            className="w-[18rem] p-0 bg-white border-r border-slate-200/80 lg:hidden"
          >
            <div className="flex flex-col h-full">
              <div className="flex items-center justify-between px-4 py-4 border-b border-slate-100">
                <div className="flex items-center gap-3">
                  <div className="rounded-lg bg-gradient-to-br from-indigo-600 to-indigo-700 text-white w-10 h-10 flex items-center justify-center font-bold shadow-md">
                    C
                  </div>
                  <div>
                    <div className="text-base font-semibold text-gray-800">
                      CAMELS
                    </div>
                    <div className="text-xs text-slate-500">
                      Trích xuất tài chính
                    </div>
                  </div>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setMobileOpen(false)}
                  className="text-slate-500 hover:text-slate-700"
                >
                  {/* <X className="w-4 h-4" /> */}
                </Button>
              </div>

              <div className="flex-1 px-3 py-4">
                <nav className="space-y-1" aria-label="Main navigation">
                  {menu.map((item) => {
                    const active =
                      pathname === item.href ||
                      (item.href !== "/" && pathname.startsWith(item.href));
                    return (
                      <Link
                        key={item.href}
                        href={item.href}
                        onClick={() => setMobileOpen(false)}
                        className={
                          "flex items-center gap-3 w-full text-left px-3 py-2.5 rounded-lg transition-all duration-200 " +
                          (active
                            ? "bg-gradient-to-r from-indigo-50 to-indigo-100/50 text-indigo-700 font-medium shadow-sm border border-indigo-200/50"
                            : "text-gray-700 hover:bg-slate-50 hover:text-gray-900 hover:shadow-sm")
                        }
                      >
                        <span
                          className={
                            active ? "text-indigo-600" : "text-slate-400"
                          }
                        >
                          {item.icon}
                        </span>
                        <span className="text-sm">{item.label}</span>
                      </Link>
                    );
                  })}
                </nav>
              </div>

              <div className="mt-auto px-4 py-4 border-t border-slate-100">
                <div className="text-xs text-slate-500">
                  v1.0 • <span className="text-slate-400">Hệ thống nội bộ</span>
                </div>
              </div>
            </div>
          </SheetContent>
        </Sheet>

        {/* Main Content */}
        <SidebarInset className="flex-1 min-h-screen min-w-0 overflow-auto">
          {/* Mobile top bar */}
          <div className="lg:hidden sticky top-0 z-40 bg-white border-b border-slate-200/80 px-4 py-3 shadow-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
                  <SheetTrigger asChild>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-slate-600 hover:text-slate-900 hover:bg-slate-100"
                    >
                      <Menu className="w-5 h-5" />
                    </Button>
                  </SheetTrigger>
                </Sheet>

                <div className="flex items-center gap-2">
                  <div className="rounded-md bg-gradient-to-br from-indigo-600 to-indigo-700 text-white w-8 h-8 flex items-center justify-center font-bold text-sm">
                    C
                  </div>
                  <span className="text-sm font-semibold text-gray-800">
                    CAMELS
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="w-full h-full">{children}</div>
        </SidebarInset>
      </div>
    </SidebarProvider>
  );
}
