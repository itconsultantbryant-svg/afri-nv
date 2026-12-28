import type { Metadata } from "next";
import { ComplianceWorkspace } from "@/features/compliance/components/compliance-workspace";

export const metadata: Metadata = {
  title: "Compliance & Risk",
  description: "Policies, licenses, audits, and risk register items.",
};

export default function CompliancePage() {
  return <ComplianceWorkspace />;
}
