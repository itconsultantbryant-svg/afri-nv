import type { Metadata } from "next";
import { AdminGate } from "@/features/admin/components/admin-gate";

export const metadata: Metadata = {
  title: "Admin",
};

export default function AdminPage() {
  return <AdminGate />;
}
