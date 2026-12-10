import type { Metadata } from "next";
import { GoalsWorkspace } from "@/features/agents/components/goals-workspace";

export const metadata: Metadata = { title: "Goals" };

export default function GoalsPage() {
  return <GoalsWorkspace />;
}
