import type { Metadata } from "next";
import { AIEmployeesWorkspace } from "@/features/agents/components/ai-employees-workspace";

export const metadata: Metadata = { title: "AI Employees" };

export default function AIEmployeesPage() {
  return <AIEmployeesWorkspace />;
}
