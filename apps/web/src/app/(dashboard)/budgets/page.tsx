import type { Metadata } from "next";
import { BudgetsWorkspace } from "@/features/finance/components/budgets-workspace";

export const metadata: Metadata = { title: "Budgets" };

export default function BudgetsPage() {
  return <BudgetsWorkspace />;
}
