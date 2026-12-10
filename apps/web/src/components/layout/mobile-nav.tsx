"use client";

import { Logo } from "@/components/shared/logo";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { ROUTES } from "@/lib/constants";
import { useUiStore } from "@/stores/ui-store";
import { AdminNavLink, NavGroups } from "@/components/layout/nav-config";

export function MobileNav() {
  const { sidebarOpen, setSidebarOpen } = useUiStore();
  const user = useAuthStore((s) => s.user);
  const isStaff = Boolean(user?.isStaff || user?.isSuperuser);

  return (
    <Sheet open={sidebarOpen} onOpenChange={setSidebarOpen}>
      <SheetContent side="left" className="flex w-[300px] flex-col p-0">
        <SheetHeader className="border-border border-b px-4 py-4 text-left">
          <SheetTitle className="sr-only">Navigation</SheetTitle>
          <SheetDescription className="sr-only">Primary app sections</SheetDescription>
          <Logo href={ROUTES.dashboard} size="sm" />
        </SheetHeader>
        <div className="flex min-h-0 flex-1 flex-col">
          <NavGroups
            variant="mobile"
            onNavigate={() => setSidebarOpen(false)}
            footer={
              <div className="border-border border-t p-2">
                <AdminNavLink isStaff={isStaff} onNavigate={() => setSidebarOpen(false)} />
              </div>
            }
          />
        </div>
      </SheetContent>
    </Sheet>
  );
}
