"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { AdminWorkspace } from "@/features/admin/components/admin-workspace";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { ROUTES } from "@/lib/constants";

export function AdminGate() {
  const router = useRouter();
  const user = useAuthStore((state) => state.user);
  const allowed = Boolean(user?.isStaff || user?.isSuperuser);

  useEffect(() => {
    if (user && !allowed) router.replace(ROUTES.dashboard);
  }, [allowed, router, user]);

  if (!allowed) {
    return <p className="text-muted-foreground p-6 text-sm">Checking your access…</p>;
  }
  return <AdminWorkspace />;
}
