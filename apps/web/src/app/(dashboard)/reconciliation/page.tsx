import type { Metadata } from "next";
import { ReconciliationWorkspace } from "@/features/finance/components/reconciliation-workspace";

export const metadata: Metadata = { title: "Reconciliation" };

export default function ReconciliationPage() {
  return <ReconciliationWorkspace />;
}
