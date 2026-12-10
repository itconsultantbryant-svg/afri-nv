import type { Metadata } from "next";
import { ApprovalsWorkspace } from "@/features/finance/components/approvals-workspace";

export const metadata: Metadata = { title: "Approvals" };

export default function ApprovalsPage() {
  return <ApprovalsWorkspace />;
}
