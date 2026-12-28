import type { Metadata } from "next";
import { ProjectsWorkspace } from "@/features/projects/components/projects-workspace";

export const metadata: Metadata = {
  title: "Projects & Tasks",
  description: "Plan projects and track execution on a live task board.",
};

export default function ProjectsPage() {
  return <ProjectsWorkspace />;
}
