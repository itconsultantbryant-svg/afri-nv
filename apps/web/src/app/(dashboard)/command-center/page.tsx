import type { Metadata } from "next";
import { CommandCenter } from "@/features/agents/components/command-center";

export const metadata: Metadata = { title: "Command Center" };

export default function CommandCenterPage() {
  return <CommandCenter />;
}
