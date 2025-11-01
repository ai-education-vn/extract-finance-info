"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Home,
  FileText as FileIcon,
  Menu,
  Settings,
  LogOut,
  User,
  Building,
  ChevronRight,
  CreditCard,
  X,
} from "lucide-react";
import { useSidebar } from "@/components/ui/sidebar";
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
  SidebarSeparator,
} from "@/components/ui/sidebar";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
} from "@/components/ui/dropdown-menu";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import Image from "next/image";

/**
 * Responsive sidebar layout for FinScope:
 * - Desktop: collapsed by default with tooltips
 * - Mobile: drawer/sheet
 * - Professional banking interface
 */

export default function AppSidebarLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname() || "/";
  const [mobileOpen, setMobileOpen] = React.useState(false);

  const mainMenu = [
    {
      href: "/",
      label: "Trang chủ",
      icon: <Home className="w-5 h-5" />,
      tooltip: "Trang chủ - Dashboard tổng quan",
    },
    {
      href: "/documents",
      label: "Tài liệu",
      icon: <FileIcon className="w-5 h-5" />,
      tooltip: "Quản lý tài liệu tài chính",
    },
    {
      href: "/references",
      label: "Tham chiếu",
      icon: <CreditCard className="w-5 h-5" />,
      tooltip: "Bảng quy đổi & công thức",
    },
  ];

  // const bottomMenu = [
  //   {
  //     href: "/settings",
  //     label: "Cài đặt",
  //     icon: <Settings className="w-5 h-5" />,
  //     tooltip: "Cài đặt hệ thống",
  //   },
  // ];

  // Mock user data - replace with actual user context
  // const user = {
  //   name: "Nguyễn Văn A",
  //   email: "nguyenvana@FinScope.vn",
  //   avatar: "",
  //   role: "Chuyên viên phân tích",
  //   branch: "Chi nhánh Hà Nội",
  // };

  const SidebarNavItem = ({
    item,
    isCollapsed = false,
  }: {
    item: any;
    isCollapsed?: boolean;
  }) => {
    const active =
      pathname === item.href ||
      (item.href !== "/" && pathname.startsWith(item.href));

    const menuButton = (
      <SidebarMenuButton
        asChild
        isActive={active}
        className={`
          relative group transition-all duration-200 
          ${
            active
              ? "bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 shadow-sm"
              : "hover:bg-slate-50"
          }
        `}
      >
        <Link
          href={item.href}
          onClick={() => setMobileOpen(false)}
          className="flex items-center gap-3 w-full px-3 py-2.5 rounded-lg"
        >
          <span
            className={`flex-shrink-0 transition-colors ${
              active
                ? "text-blue-600"
                : "text-slate-500 group-hover:text-slate-700"
            }`}
          >
            {item.icon}
          </span>
          <span className="text-sm font-medium group-data-[state=collapsed]:hidden truncate">
            {item.label}
          </span>
          {active && (
            <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-blue-600 rounded-r-full" />
          )}
        </Link>
      </SidebarMenuButton>
    );

    if (isCollapsed) {
      return (
        <TooltipProvider>
          <Tooltip delayDuration={300}>
            <TooltipTrigger asChild>{menuButton}</TooltipTrigger>
            <TooltipContent side="right" className="font-medium">
              {item.tooltip || item.label}
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      );
    }

    return menuButton;
  };

  // Header toggle that shows Menu when sidebar is collapsed and an X when expanded.
  function HeaderToggle() {
    // This hook is safe here because HeaderToggle is rendered inside SidebarProvider.
    const { state, toggleSidebar } = useSidebar();

    if (state === "collapsed") {
      return (
        <SidebarTrigger className="text-slate-400 hover:text-slate-600 hover:bg-slate-100 p-2 rounded-lg transition-all duration-200">
          <Menu className="w-5 h-5" />
        </SidebarTrigger>
      );
    }

    return (
      <Button
        variant="ghost"
        size="icon"
        onClick={() => toggleSidebar()}
        className="absolute right-3 top-3 z-20 text-slate-400 hover:text-slate-600 hover:bg-slate-100 p-2 rounded-lg transition-all duration-200 group-data-[state=collapsed]:hidden"
      >
        <X className="w-5 h-5" />
      </Button>
    );
  }

  return (
    <TooltipProvider>
      <SidebarProvider defaultOpen={false}>
        <div className="flex w-full min-h-screen bg-slate-50">
          {/* Desktop Sidebar */}
          <div className="hidden lg:block">
            <Sidebar
              side="left"
              variant="sidebar"
              collapsible="icon"
              className="bg-white flex-shrink-0 border-r border-slate-200 shadow-lg transition-all duration-300 ease-in-out"
            >
              <SidebarHeader className="relative flex justify-between px-3 py-4 border-b border-slate-100">
                <div className="flex items-center gap-3 group-data-[state=collapsed]:justify-center">
                  <div className="relative group-data-[state=collapsed]:hidden">
                    <div className="w-10 h-10 rounded-xl overflow-hidden bg-gradient-to-br from-white to-blue-50 shadow-md border border-blue-100/60">
                      <Image
                        src="/financial-report.png"
                        alt="FinScope"
                        width={40}
                        height={40}
                        className="object-cover w-10 h-10"
                      />
                    </div>
                    {/* <div className="absolute -bottom-1 -right-1 w-4 h-4 bg-green-500 rounded-full border-2 border-white" /> */}
                  </div>
                  <div className="group-data-[state=collapsed]:hidden">
                    <div className="text-base font-bold text-gray-800">
                      FinScope
                    </div>
                    <div className="text-xs text-blue-600 font-medium">
                      Financial Analysis
                    </div>
                  </div>
                </div>

                {/* Toggle button: shows menu icon when collapsed, shows X when expanded */}
                <HeaderToggle />
              </SidebarHeader>

              <SidebarContent className="px-2 py-4">
                <SidebarMenu className="space-y-1">
                  {mainMenu.map((item) => (
                    <SidebarMenuItem key={item.href}>
                      <SidebarNavItem item={item} isCollapsed />
                    </SidebarMenuItem>
                  ))}
                </SidebarMenu>

                <SidebarSeparator className="my-6 bg-slate-200" />

                <SidebarMenu className="space-y-1">
                  {/* {bottomMenu.map((item) => (
                    <SidebarMenuItem key={item.href}>
                      <SidebarNavItem item={item} isCollapsed />
                    </SidebarMenuItem>
                  ))} */}
                </SidebarMenu>
              </SidebarContent>

              <SidebarFooter className="mt-auto px-2 py-4 border-t border-slate-100">
                {/* User Avatar - Collapsed */}
                {/* <div className="group-data-[state=collapsed]:block hidden">
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button
                        variant="ghost"
                        className="w-full p-2 h-auto hover:bg-slate-50 rounded-lg"
                      >
                        <Avatar className="w-8 h-8">
                          <AvatarImage src={user.avatar} />
                          <AvatarFallback className="bg-blue-100 text-blue-700 text-xs font-semibold">
                            {user.name.charAt(0)}
                          </AvatarFallback>
                        </Avatar>
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent
                      side="right"
                      align="end"
                      className="w-64"
                    >
                      <div className="px-3 py-2">
                        <div className="font-medium text-sm">{user.name}</div>
                        <div className="text-xs text-slate-500">
                          {user.role}
                        </div>
                        <div className="text-xs text-slate-400">
                          {user.branch}
                        </div>
                      </div>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem>
                        <User className="w-4 h-4 mr-2" />
                        Thông tin cá nhân
                      </DropdownMenuItem>
                      <DropdownMenuItem>
                        <Settings className="w-4 h-4 mr-2" />
                        Cài đặt
                      </DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem className="text-red-600">
                        <LogOut className="w-4 h-4 mr-2" />
                        Đăng xuất
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div> */}

                {/* User Info - Expanded */}
                {/* <div className="group-data-[state=collapsed]:hidden">
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button
                        variant="ghost"
                        className="w-full p-3 h-auto hover:bg-slate-50 rounded-lg text-left"
                      >
                        <div className="flex items-center gap-3 w-full">
                          <Avatar className="w-9 h-9">
                            <AvatarImage src={user.avatar} />
                            <AvatarFallback className="bg-blue-100 text-blue-700 font-semibold">
                              {user.name.charAt(0)}
                            </AvatarFallback>
                          </Avatar>
                          <div className="flex-1 min-w-0">
                            <div className="font-medium text-sm truncate">
                              {user.name}
                            </div>
                            <div className="text-xs text-slate-500 truncate">
                              {user.role}
                            </div>
                          </div>
                          <ChevronRight className="w-4 h-4 text-slate-400" />
                        </div>
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent
                      side="right"
                      align="end"
                      className="w-64"
                    >
                      <div className="px-3 py-2">
                        <div className="font-medium text-sm">{user.name}</div>
                        <div className="text-xs text-slate-500">
                          {user.email}
                        </div>
                        <div className="text-xs text-slate-400">
                          {user.branch}
                        </div>
                      </div>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem>
                        <User className="w-4 h-4 mr-2" />
                        Thông tin cá nhân
                      </DropdownMenuItem>
                      <DropdownMenuItem>
                        <Settings className="w-4 h-4 mr-2" />
                        Cài đặt
                      </DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem className="text-red-600">
                        <LogOut className="w-4 h-4 mr-2" />
                        Đăng xuất
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div> */}

                <div className="text-xs text-slate-400 mt-3 px-2 group-data-[state=collapsed]:hidden">
                  v1.0
                </div>
              </SidebarFooter>
            </Sidebar>
          </div>

          {/* Mobile / Tablet Drawer */}
          <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
            <SheetContent
              side="left"
              className="w-[20rem] p-0 bg-white border-r border-slate-200 lg:hidden"
            >
              <div className="flex flex-col h-full">
                <div className="flex items-center gap-3 px-4 py-4 border-b border-slate-100">
                  <div className="relative">
                    <div className="w-10 h-10 rounded-xl overflow-hidden bg-transparent shadow-sm">
                      <Image
                        src="/financial-report.png"
                        alt="FinScope"
                        width={40}
                        height={40}
                        className="object-cover w-10 h-10"
                      />
                    </div>
                    {/* <div className="absolute -bottom-1 -right-1 w-4 h-4 bg-green-500 rounded-full border-2 border-white" /> */}
                  </div>
                  <div>
                    <div className="text-base font-bold text-gray-800">
                      FinScope
                    </div>
                    <div className="text-xs text-blue-600 font-medium">
                      Financial Analysis
                    </div>
                  </div>
                </div>

                <div className="flex-1 px-3 py-4">
                  <nav className="space-y-1" aria-label="Main navigation">
                    {mainMenu.map((item) => {
                      const active =
                        pathname === item.href ||
                        (item.href !== "/" && pathname.startsWith(item.href));
                      return (
                        <Link
                          key={item.href}
                          href={item.href}
                          onClick={() => setMobileOpen(false)}
                          className={`
                            flex items-center gap-3 w-full text-left px-3 py-3 rounded-lg transition-all duration-200 
                            ${
                              active
                                ? "bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 font-medium shadow-sm border border-blue-200/50"
                                : "text-gray-700 hover:bg-slate-50 hover:text-gray-900 hover:shadow-sm"
                            }
                          `}
                        >
                          <span
                            className={
                              active ? "text-blue-600" : "text-slate-500"
                            }
                          >
                            {item.icon}
                          </span>
                          <span className="text-sm font-medium">
                            {item.label}
                          </span>
                        </Link>
                      );
                    })}
                  </nav>

                  <div className="my-6 border-t border-slate-200" />

                  <nav className="space-y-1">
                    {/* {bottomMenu.map((item) => {
                      const active =
                        pathname === item.href ||
                        (item.href !== "/" && pathname.startsWith(item.href));
                      return (
                        <Link
                          key={item.href}
                          href={item.href}
                          onClick={() => setMobileOpen(false)}
                          className={`
                            flex items-center gap-3 w-full text-left px-3 py-3 rounded-lg transition-all duration-200
                            ${
                              active
                                ? "bg-gradient-to-r from-blue-50 to-blue-100 text-blue-700 font-medium"
                                : "text-gray-700 hover:bg-slate-50"
                            }
                          `}
                        >
                          <span
                            className={
                              active ? "text-blue-600" : "text-slate-500"
                            }
                          >
                            {item.icon}
                          </span>
                          <span className="text-sm font-medium">
                            {item.label}
                          </span>
                        </Link>
                      );
                    })} */}
                  </nav>
                </div>

                {/* Mobile User Section */}
                {/* <div className="mt-auto border-t border-slate-100 p-4">
                  <div className="flex items-center gap-3 mb-3">
                    <Avatar className="w-10 h-10">
                      <AvatarImage src={user.avatar} />
                      <AvatarFallback className="bg-blue-100 text-blue-700 font-semibold">
                        {user.name.charAt(0)}
                      </AvatarFallback>
                    </Avatar>
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-sm truncate">
                        {user.name}
                      </div>
                      <div className="text-xs text-slate-500 truncate">
                        {user.role}
                      </div>
                    </div>
                  </div>
                  <div className="text-xs text-slate-400">
                    v2.0.1 • FinScope Internal System
                  </div>
                </div> */}
              </div>
            </SheetContent>
          </Sheet>

          {/* Main Content */}
          <SidebarInset className="flex-1 min-h-screen min-w-0 overflow-auto">
            {/* Mobile top bar */}
            <div className="lg:hidden sticky top-0 z-40 bg-white/95 backdrop-blur-sm border-b border-slate-200 px-4 py-3 shadow-sm">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
                    <SheetTrigger asChild>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-slate-600 hover:text-slate-900 hover:bg-slate-100 p-2"
                      >
                        <Menu className="w-5 h-5" />
                      </Button>
                    </SheetTrigger>
                  </Sheet>

                  <div className="flex items-center gap-2">
                    <div className="w-10 h-10 rounded-xl overflow-hidden bg-transparent shadow-sm">
                      <Image
                        src="/financial-report.png"
                        alt="FinScope"
                        width={40}
                        height={40}
                        className="object-cover w-10 h-10"
                      />
                    </div>
                    <span className="text-sm font-bold text-gray-800">
                      FinScope
                    </span>
                  </div>
                </div>
                {/* 
                <Avatar className="w-8 h-8">
                  <AvatarImage src={user.avatar} />
                  <AvatarFallback className="bg-blue-100 text-blue-700 text-xs font-semibold">
                    {user.name.charAt(0)}
                  </AvatarFallback>
                </Avatar> */}
              </div>
            </div>

            <div className="w-full h-full">{children}</div>
          </SidebarInset>
        </div>
      </SidebarProvider>
    </TooltipProvider>
  );
}
