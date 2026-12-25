import type { LucideIcon } from "lucide-react";
import {
  BellRing,
  BookOpen,
  FileText,
  LifeBuoy,
  MessageCircle,
  Receipt,
  ShieldCheck,
  Users,
} from "lucide-react";
import { ROUTES } from "@/lib/constants";

export type NovixaService = {
  id: string;
  title: string;
  summary: string;
  href: string;
  icon: LucideIcon;
  highlight?: string;
};

export const NOVIXA_SERVICES: NovixaService[] = [
  {
    id: "crm",
    title: "Lead & Customer CRM",
    summary: "Keep every prospect, contact, deal, and client conversation in one clear pipeline.",
    href: ROUTES.crm,
    icon: Users,
    highlight: "Sell",
  },
  {
    id: "proposals",
    title: "AI Proposals & Emails",
    summary:
      "Turn client details into polished quotations, proposals, and follow-up emails faster.",
    href: ROUTES.marketing,
    icon: FileText,
    highlight: "Create",
  },
  {
    id: "follow-up",
    title: "Automated Follow-ups",
    summary: "Schedule reminders and next actions so qualified leads never go cold.",
    href: ROUTES.automations,
    icon: BellRing,
    highlight: "Follow up",
  },
  {
    id: "knowledge",
    title: "Business Knowledge Assistant",
    summary:
      "Get grounded answers from your services, policies, documents, and client information.",
    href: ROUTES.knowledge,
    icon: BookOpen,
  },
  {
    id: "support",
    title: "Customer Support Inbox",
    summary: "Manage customer questions and use AI to draft fast, consistent responses.",
    href: ROUTES.support,
    icon: LifeBuoy,
  },
  {
    id: "whatsapp",
    title: "WhatsApp Integration",
    summary:
      "Connect conversations and client follow-ups to the channel your customers already use.",
    href: ROUTES.support,
    icon: MessageCircle,
  },
  {
    id: "invoices",
    title: "Invoices & Receivables",
    summary:
      "Issue client invoices, record payments received outside Novixa, and track what you are owed.",
    href: ROUTES.invoices,
    icon: Receipt,
    highlight: "Track receivables",
  },
];

export type ProductPillar = {
  id: string;
  title: string;
  summary: string;
  icon: LucideIcon;
};

/** Shared top-3 product bullets used on the landing page and About page. */
export const PRODUCT_PILLARS: ProductPillar[] = [
  {
    id: "whatsapp",
    title: "WhatsApp integration",
    summary:
      "Connect your own Meta business Page and WhatsApp account, keep client conversations in one place, and publish only after human approval.",
    icon: MessageCircle,
  },
  {
    id: "proposals",
    title: "AI proposals & emails",
    summary:
      "Turn client notes and CRM records into grounded proposals, quotations, and follow-up emails you can review before sending.",
    icon: FileText,
  },
  {
    id: "approvals",
    title: "Human-approved workflows",
    summary:
      "Sensitive actions — payments, publishing, and outbound messages — wait for a named approver and are written to an audit log.",
    icon: ShieldCheck,
  },
];

// Pricing lives in one canonical module; keep this re-export for older imports.
export { PUBLIC_PLANS as NOVIXA_PLANS } from "@/config/plans";

export const FOUNDER = {
  name: "Samson Bryant",
  role: "Founder & CEO",
  title: "Developer & TechPreneur",
  bio: [
    "Samson Bryant is a developer and techpreneur building practical AI systems for real businesses—especially teams that need modern software without the complexity tax.",
    "With Novixa, his focus is an AI business operating system: one place to run assistants, workflows, knowledge, CRM, and customer operations with clear paths to subscribe and scale.",
    "Based in Liberia, Samson is building Novixa for African operators first—local payment rails, clear product value, and software that helps teams move faster every day.",
  ],
} as const;
