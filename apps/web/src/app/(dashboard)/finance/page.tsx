import type { Metadata } from "next";
import { FinanceOverview } from "@/features/finance/components/finance-overview";

export const metadata: Metadata = { title: "Finance" };

export default function FinancePage() {
  return <FinanceOverview />;
}
