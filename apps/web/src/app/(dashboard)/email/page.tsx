import type { Metadata } from "next";
import { EmailWorkspace } from "@/features/email/components/email-workspace";

export const metadata: Metadata = {
  title: "Email",
  description: "Read, draft, and send Gmail with AI assistance.",
};

export default function EmailPage() {
  return <EmailWorkspace />;
}
