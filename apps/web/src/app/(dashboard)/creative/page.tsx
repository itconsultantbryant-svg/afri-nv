import type { Metadata } from "next";
import { CreativeStudio } from "@/features/creative/components/creative-studio";

export const metadata: Metadata = {
  title: "Creative Studio",
  description: "Generate flyers, postcards, brochures, and images in real time.",
};

export default function CreativePage() {
  return <CreativeStudio />;
}
