import type { Metadata } from "next";
import { OperationsWorkspace } from "@/features/operations/components/operations-workspace";

export const metadata: Metadata = {
  title: "Business Operations",
  description:
    "Departments, assets, software licenses, contracts, and business objectives in one operating backbone.",
};

export default function OperationsPage() {
  return <OperationsWorkspace />;
}
