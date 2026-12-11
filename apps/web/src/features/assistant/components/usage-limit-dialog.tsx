"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import type { AssistantMessage } from "@/features/assistant/types";
import { ROUTES } from "@/lib/constants";

/**
 * Opens only when the assistant returns a ``[usage-limit]`` reply, so the user
 * is not nagged before reaching a cap.
 */
export function UsageLimitDialog({ messages }: { messages: AssistantMessage[] }) {
  const [dismissed, setDismissed] = useState<string | null>(null);
  const limitMessage = useMemo(
    () =>
      [...messages]
        .reverse()
        .find(
          (message) => message.role === "assistant" && message.content.startsWith("[usage-limit]"),
        ),
    [messages],
  );
  const open = Boolean(limitMessage && limitMessage.id !== dismissed);
  const body = limitMessage?.content.replace(/^\[usage-limit\]\s*/, "") ?? "";

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) setDismissed(limitMessage?.id ?? null);
      }}
    >
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>AI usage limit reached</DialogTitle>
          <DialogDescription>
            Your workspace hit its token allowance for this period.
          </DialogDescription>
        </DialogHeader>
        <p className="text-muted-foreground text-sm leading-relaxed">{body}</p>
        <DialogFooter className="flex-col gap-2 sm:flex-row">
          <Button asChild variant="outline">
            <Link href={`${ROUTES.settings}#ai-usage`}>Usage settings</Link>
          </Button>
          <Button asChild>
            <Link href={ROUTES.billing}>Upgrade plan</Link>
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
