import type { Metadata } from "next";
import { AccountingWorkspace } from "@/features/finance/components/accounting-workspace";

export const metadata: Metadata = { title: "Accounting" };

export default function AccountingPage() {
  return <AccountingWorkspace />;
}
