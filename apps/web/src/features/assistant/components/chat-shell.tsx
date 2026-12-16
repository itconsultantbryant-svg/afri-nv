"use client";

import { useState } from "react";
import { PanelLeft, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { MessageList } from "@/features/assistant/components/message-list";
import { MessageInput } from "@/features/assistant/components/message-input";
import { ConversationSidebar } from "@/features/assistant/components/conversation-sidebar";
import { UsageLimitDialog } from "@/features/assistant/components/usage-limit-dialog";
import { ExportMenu } from "@/features/exports/components/export-menu";
import { useMessages, useAssistantModel } from "@/features/assistant/hooks/use-assistant";
import { useAssistantStore } from "@/features/assistant/stores/assistant-store";

export function ChatShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const activeConversationId = useAssistantStore((state) => state.activeConversationId);
  const { data: messages = [], isLoading } = useMessages(activeConversationId);
  const { data: model } = useAssistantModel();
  const exportContent = messages
    .map((message) => `${message.role === "user" ? "## You" : "## Novixa"}\n\n${message.content}`)
    .join("\n\n");

  return (
    <div className="border-border -mx-4 -mb-6 flex h-[calc(100vh-4rem)] min-h-[560px] overflow-hidden border-t md:-mx-6 md:-mb-8">
      <div className="hidden md:flex">
        <ConversationSidebar />
      </div>

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="border-border flex items-center gap-2 border-b px-3 py-2 md:hidden">
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => setMobileOpen(true)}
            aria-label="Open conversations"
          >
            <PanelLeft className="h-4 w-4" />
            Chats
          </Button>
          <p className="text-muted-foreground truncate text-sm">
            {activeConversationId ? "Conversation" : "New chat"}
          </p>
        </div>

        <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
          <SheetContent side="left" className="w-[300px] p-0">
            <SheetHeader className="sr-only">
              <SheetTitle>Conversations</SheetTitle>
              <SheetDescription>Browse and open assistant conversations.</SheetDescription>
            </SheetHeader>
            <ConversationSidebar onSelect={() => setMobileOpen(false)} />
          </SheetContent>
        </Sheet>

        <div className="border-border text-muted-foreground flex items-center gap-2 border-b px-3 py-1.5 text-[11px]">
          <Sparkles className="text-primary h-3.5 w-3.5" aria-hidden />
          <span className="text-foreground font-semibold">{model?.name ?? "Novixa AI"}</span>
          {model ? (
            <span className="hidden md:inline">
              · {model.provider}
              {model.rotation ? " · rotating models" : ""}
            </span>
          ) : null}
          <span className="bg-muted ml-auto rounded-full px-2 py-0.5 font-medium">
            {model?.configured ? "Live model" : "Preview model"}
          </span>
          <ExportMenu
            compact
            formats={["pdf", "docx"]}
            title="Novixa AI conversation"
            content={exportContent}
          />
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto">
          <MessageList messages={messages} isLoading={Boolean(activeConversationId) && isLoading} />
        </div>

        <MessageInput />
        <UsageLimitDialog messages={messages} />
      </div>
    </div>
  );
}
