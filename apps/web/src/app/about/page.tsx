import type { Metadata } from "next";
import { AboutPage } from "@/features/marketing/components/about-page";

export const metadata: Metadata = {
  title: "About",
  description:
    "Learn about Novixa — an AI business operating system built for real operators, with practical workflows, clear pricing, and human oversight.",
};

export default function AboutRoute() {
  return <AboutPage />;
}
