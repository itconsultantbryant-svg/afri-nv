import type { Metadata } from "next";
import { InvoicesWorkspace } from "@/features/finance/components/invoices-workspace";

export const metadata: Metadata = { title: "Invoices" };

export default function InvoicesPage() {
  return <InvoicesWorkspace />;
}
