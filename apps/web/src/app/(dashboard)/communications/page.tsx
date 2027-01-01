import type { Metadata } from "next";
import { CommunicationsWorkspace } from "@/features/communications/components/communications-workspace";

export const metadata: Metadata = {
  title: "Communications",
  description: "Announcements, team channels, and direct messages for your organization.",
};

export default function CommunicationsPage() {
  return <CommunicationsWorkspace />;
}
