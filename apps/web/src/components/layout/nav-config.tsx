"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useMemo, useState } from "react";
import {
  BadgeCheck,
  BarChart3,
  BookOpen,
  BookOpenCheck,
  Bot,
  Building2,
  ChevronDown,
  Code2,
  Coins,
  CreditCard,
  FileText,
  FolderKanban,
  GitBranch,
  Landmark,
  LayoutDashboard,
  LifeBuoy,
  LineChart,
  Mail,
  Megaphone,
  MessagesSquare,
  Package,
  Palette,
  PieChart,
  Plug,
  Radar,
  Receipt,
  Scale,
  Settings,
  Settings2,
  Shield,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
  Truck,
  UserCog,
  Users,
  Video,
  Wallet,
  Zap,
  type LucideIcon as LucideIconType,
} from "lucide-react";
import { ADMIN_NAV_ITEM, NAV_GROUPS, type NavGroup, type NavItem } from "@/lib/constants";
import { cn } from "@/lib/utils/cn";

export const NAV_ICONS: Record<string, LucideIconType> = {
  LayoutDashboard,
  Package,
  Palette,
  Plug,
  Scale,
  Radar,
  Bot,
  Target,
  Wallet,
  BookOpenCheck,
  PieChart,
  Receipt,
  Truck,
  Coins,
  Landmark,
  BadgeCheck,
  Users,
  LifeBuoy,
  Megaphone,
  MessagesSquare,
  Building2,
  UserCog,
  Settings2,
  FolderKanban,
  TrendingUp,
  Sparkles,
  GitBranch,
  Zap,
  BookOpen,
  FileText,
  Video,
  BarChart3,
  LineChart,
  Mail,
  CreditCard,
  Shield,
  ShieldCheck,
  Code2,
  Settings,
};

function isActive(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function useVisibleNavGroups(isStaff: boolean): NavGroup[] {
  return useMemo(
    () =>
      NAV_GROUPS.map((group) => ({
        ...group,
        items: group.items.filter((item) => !item.staffOnly || isStaff),
      })).filter((group) => group.items.length > 0),
    [isStaff],
  );
}

type NavGroupsProps = {
  collapsed?: boolean;
  variant?: "desktop" | "mobile";
  onNavigate?: () => void;
  footer?: React.ReactNode;
};

/**
 * Renders expandable navigation groups. Used by both the desktop sidebar and
 * the mobile sheet so the two never drift apart.
 */
export function NavGroups({
  collapsed = false,
  variant = "desktop",
  onNavigate,
  footer,
}: NavGroupsProps) {
  const pathname = usePathname();
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({});

  const activeGroupId = useMemo(() => {
    const group = NAV_GROUPS.find((g) => g.items.some((item) => isActive(pathname, item.href)));
    return group?.id;
  }, [pathname]);

  function toggle(groupId: string) {
    setOpenGroups((prev) => ({ ...prev, [groupId]: !prev[groupId] }));
  }

  const itemClass = (active: boolean) =>
    cn(
      "focus-visible:ring-ring group relative flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2",
      active
        ? "bg-sidebar-accent text-sidebar-accent-foreground"
        : "text-sidebar-foreground/70 hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground",
      collapsed && "justify-center px-2",
    );

  if (collapsed) {
    const items = NAV_GROUPS.flatMap((group) => group.items);
    return (
      <>
        <nav className="flex flex-1 flex-col items-center gap-1 overflow-y-auto p-2">
          {items.map((item) => {
            const Icon = NAV_ICONS[item.icon] ?? LayoutDashboard;
            const active = isActive(pathname, item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                title={item.title}
                aria-label={item.title}
                aria-current={active ? "page" : undefined}
                className={itemClass(active)}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden />
              </Link>
            );
          })}
        </nav>
        {footer}
      </>
    );
  }

  return (
    <>
      <nav
        className={cn(
          "flex flex-1 flex-col gap-1 overflow-y-auto p-3",
          variant === "mobile" && "text-[15px]",
        )}
        aria-label="Sidebar"
      >
        {NAV_GROUPS.map((group) => {
          const GroupIcon = NAV_ICONS[group.icon] ?? LayoutDashboard;
          const containsActive = group.items.some((item) => isActive(pathname, item.href));
          const open = openGroups[group.id] ?? (containsActive || group.id === activeGroupId);

          return (
            <div key={group.id} className="flex flex-col">
              <button
                type="button"
                onClick={() => toggle(group.id)}
                aria-expanded={open}
                className={cn(
                  "flex items-center gap-2 rounded-md px-3 py-1.5 text-[11px] font-semibold uppercase tracking-wider transition-colors",
                  containsActive
                    ? "text-sidebar-accent-foreground"
                    : "text-sidebar-foreground/45 hover:text-sidebar-foreground/80",
                )}
              >
                <GroupIcon className="h-3.5 w-3.5" aria-hidden />
                <span className="flex-1 text-left">{group.title}</span>
                <ChevronDown
                  className={cn("h-3.5 w-3.5 transition-transform", open ? "" : "-rotate-90")}
                  aria-hidden
                />
              </button>
              {open ? (
                <div className="mt-0.5 flex flex-col gap-0.5">
                  {group.items.map((item) => {
                    const Icon = NAV_ICONS[item.icon] ?? LayoutDashboard;
                    const active = isActive(pathname, item.href);
                    return (
                      <Link
                        key={item.href}
                        href={item.href}
                        onClick={onNavigate}
                        aria-current={active ? "page" : undefined}
                        className={itemClass(active)}
                      >
                        {active ? (
                          <span className="bg-primary absolute inset-y-1.5 left-0 w-0.5 rounded-full" />
                        ) : null}
                        <Icon className="h-4 w-4 shrink-0" aria-hidden />
                        <span className="truncate">{item.title}</span>
                      </Link>
                    );
                  })}
                </div>
              ) : null}
            </div>
          );
        })}
      </nav>
      {footer}
    </>
  );
}

export function AdminNavLink({
  collapsed = false,
  isStaff,
  onNavigate,
}: {
  collapsed?: boolean;
  isStaff: boolean;
  onNavigate?: () => void;
}) {
  const pathname = usePathname();
  if (!isStaff) return null;
  const Icon = NAV_ICONS[ADMIN_NAV_ITEM.icon] ?? ShieldCheck;
  const active = isActive(pathname, ADMIN_NAV_ITEM.href);
  return (
    <Link
      href={ADMIN_NAV_ITEM.href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={cn(
        "focus-visible:ring-ring flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2",
        active
          ? "bg-primary/15 text-primary"
          : "text-sidebar-foreground/70 hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground",
        collapsed && "justify-center px-2",
      )}
      title={collapsed ? ADMIN_NAV_ITEM.title : undefined}
    >
      <Icon className="h-4 w-4 shrink-0" aria-hidden />
      {!collapsed ? <span>{ADMIN_NAV_ITEM.title}</span> : null}
    </Link>
  );
}

export type { NavItem };
