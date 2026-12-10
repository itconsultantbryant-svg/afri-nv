import type { Metadata } from "next";
import { PettyCashWorkspace } from "@/features/finance/components/petty-cash-workspace";

export const metadata: Metadata = { title: "Petty Cash" };

export default function PettyCashPage() {
  return <PettyCashWorkspace />;
}
