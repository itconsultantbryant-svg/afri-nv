import type { Metadata } from "next";
import { ProcurementWorkspace } from "@/features/procurement/components/procurement-workspace";

export const metadata: Metadata = {
  title: "Procurement & Inventory",
  description: "Purchase requests, approvals, and inventory movements.",
};

export default function ProcurementPage() {
  return <ProcurementWorkspace />;
}
