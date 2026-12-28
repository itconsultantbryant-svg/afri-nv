import type { Metadata } from "next";
import { HrWorkspace } from "@/features/hr/components/hr-workspace";

export const metadata: Metadata = {
  title: "Human Resources",
  description: "Employee records, contracts, and leave decisions.",
};

export default function HrPage() {
  return <HrWorkspace />;
}
