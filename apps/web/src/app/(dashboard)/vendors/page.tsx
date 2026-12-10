import type { Metadata } from "next";
import { VendorsWorkspace } from "@/features/finance/components/vendors-workspace";

export const metadata: Metadata = { title: "Vendors & Bills" };

export default function VendorsPage() {
  return <VendorsWorkspace />;
}
