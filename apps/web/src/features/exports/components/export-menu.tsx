"use client";

import { useState } from "react";
import { FileText, FileType2, Presentation } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useActiveOrganizationId } from "@/features/organizations/hooks/use-organizations";
import {
  downloadExport,
  type ExportFormat,
  type ExportSlide,
} from "@/features/exports/api/export-api";
import { cn } from "@/lib/utils/cn";
import { toast } from "sonner";

type ExportMenuProps = {
  title: string;
  content: string;
  slides?: ExportSlide[];
  formats?: ExportFormat[];
  className?: string;
  compact?: boolean;
};

const LABELS: Record<ExportFormat, string> = {
  pdf: "PDF",
  docx: "Word",
  pptx: "Slides",
};

const ICONS = {
  pdf: FileText,
  docx: FileType2,
  pptx: Presentation,
} as const;

/** One-click PDF / Word / PowerPoint export for a piece of workspace content. */
export function ExportMenu({
  title,
  content,
  slides,
  formats = ["pdf", "docx"],
  className,
  compact = false,
}: ExportMenuProps) {
  const organizationId = useActiveOrganizationId();
  const [busy, setBusy] = useState<ExportFormat | null>(null);
  const disabled = !organizationId || !content.trim() || Boolean(busy);

  async function run(format: ExportFormat) {
    if (!organizationId) {
      toast.error("Select a workspace first.");
      return;
    }
    setBusy(format);
    try {
      await downloadExport({ title, content, format, slides }, organizationId);
      toast.success(`${LABELS[format]} file downloaded`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Export failed");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className={cn("flex flex-wrap items-center gap-1.5", className)}>
      {!compact ? <span className="text-muted-foreground text-xs">Export</span> : null}
      {formats.map((format) => {
        const Icon = ICONS[format];
        return (
          <Button
            key={format}
            type="button"
            size="sm"
            variant="outline"
            disabled={disabled}
            onClick={() => void run(format)}
            title={`Download as ${LABELS[format]}`}
          >
            <Icon className="h-3.5 w-3.5" aria-hidden />
            {busy === format ? "…" : LABELS[format]}
          </Button>
        );
      })}
    </div>
  );
}
