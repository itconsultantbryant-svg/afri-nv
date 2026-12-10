import type { Metadata } from "next";
import { DepartmentWorkspace } from "@/features/agents/components/department-workspace";

export const metadata: Metadata = { title: "Department" };

export default async function DepartmentPage({
  params,
}: {
  params: Promise<{ department: string }>;
}) {
  const { department } = await params;
  return <DepartmentWorkspace slug={department} />;
}
