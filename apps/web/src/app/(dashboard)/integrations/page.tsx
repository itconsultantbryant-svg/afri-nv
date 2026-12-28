import type { Metadata } from "next";
import { IntegrationsWorkspace } from "@/features/integrations/components/integrations-workspace";

export const metadata: Metadata = {
  title: "Integrations Marketplace",
  description: "Connect productivity, accounting, automation, and AI providers.",
};

export default function IntegrationsPage() {
  return <IntegrationsWorkspace />;
}
