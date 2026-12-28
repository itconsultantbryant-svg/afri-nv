"use client";

import { PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { Logo } from "@/components/shared/logo";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { cn } from "@/lib/utils/cn";
import { ROUTES } from "@/lib/constants";
import { useUiStore } from "@/stores/ui-store";
import { AdminNavLink, NavGroups } from "@/components/layout/nav-config";

export function Sidebar() {
  const { sidebarCollapsed, toggleSidebarCollapsed } = useUiStore();
  const user = useAuthStore((s) => s.user);
  const isStaff = Boolean(user?.isStaff || user?.isSuperuser);

  return (
    <aside
      data-guide="sidebar"
      className={cn(
        "border-sidebar-border bg-sidebar text-sidebar-foreground hidden h-screen flex-col border-r transition-[width] duration-200 md:flex",
        sidebarCollapsed ? "w-[72px]" : "w-64",
      )}
      aria-label="Main navigation"
    >
      <div
        className={cn(
          "from-primary/10 flex h-16 items-center bg-gradient-to-r to-transparent px-4",
          sidebarCollapsed ? "justify-center" : "justify-between",
        )}
      >
        <Logo showWordmark={!sidebarCollapsed} href={ROUTES.dashboard} size="sm" />
        {!sidebarCollapsed ? (
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSidebarCollapsed}
            aria-label="Collapse sidebar"
            className="h-8 w-8"
          >
            <PanelLeftClose className="h-4 w-4" />
          </Button>
        ) : null}
      </div>

      {sidebarCollapsed ? (
        <div className="flex justify-center pb-2">
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSidebarCollapsed}
            aria-label="Expand sidebar"
            className="h-8 w-8"
          >
            <PanelLeftOpen className="h-4 w-4" />
          </Button>
        </div>
      ) : null}

      <Separator className="bg-sidebar-border" />

      <NavGroups
        collapsed={sidebarCollapsed}
        variant="desktop"
        footer={
          <div className="border-sidebar-border border-t p-2">
            <AdminNavLink collapsed={sidebarCollapsed} isStaff={isStaff} />
            {!sidebarCollapsed ? (
              <div className="flex items-center justify-between px-3 py-2">
                <p className="text-muted-foreground text-[11px] font-medium">AI Business OS</p>
                <span className="flex items-center gap-1 text-[10px] text-emerald-600 dark:text-emerald-400">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> Live
                </span>
              </div>
            ) : null}
          </div>
        }
      />
    </aside>
  );
}
