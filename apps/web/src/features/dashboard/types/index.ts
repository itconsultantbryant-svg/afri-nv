import type { ActivityItem, DashboardStats } from "@/types/api";

export type DashboardOverview = {
  stats: DashboardStats;
  activity: ActivityItem[];
};

export type ActionInsight = {
  id: string;
  title: string;
  message: string;
  href: string;
  section: string;
  severity: "critical" | "warning" | "info";
  action: string;
};
