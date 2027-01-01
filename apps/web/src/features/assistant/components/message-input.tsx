"use client";

import { useRef, useState } from "react";
import { ImagePlus, Loader2, Paperclip, Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { VoiceInputButton } from "@/features/assistant/components/voice-input-button";
import { useSendMessage, useUploadAssistantFile } from "@/features/assistant/hooks/use-assistant";
import { useAssistantStore } from "@/features/assistant/stores/assistant-store";
import type { UploadResult } from "@/features/assistant/types";

export function MessageInput() {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const draft = useAssistantStore((state) => state.draft);
  const setDraft = useAssistantStore((state) => state.setDraft);
  const activeConversationId = useAssistantStore((state) => state.activeConversationId);
  const addPendingAttachmentId = useAssistantStore((state) => state.addPendingAttachmentId);

  const send = useSendMessage();
  const upload = useUploadAssistantFile();

  const [previews, setPreviews] = useState<UploadResult[]>([]);

  async function onFilesSelected(files: FileList | null) {
    if (!files?.length) return;
    for (const file of Array.from(files)) {
      const uploaded = await upload.mutateAsync(file);
      addPendingAttachmentId(uploaded.id);
      setPreviews((prev) => [...prev, uploaded]);
    }
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    const content = draft.trim();
    if (!content && previews.length === 0) return;

    send.mutate(
      {
        conversationId: activeConversationId,
        content: content || "(attachment)",
        attachments: previews.map((preview) => ({
          url: preview.url,
          name: preview.name,
          mimeType: preview.mimeType,
          size: preview.size,
        })),
      },
      {
        onSuccess: () => setPreviews([]),
      },
    );
  }

  function onKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      onSubmit(event);
    }
  }

  return (
    <form
      onSubmit={onSubmit}
      className="border-border bg-background/95 border-t p-3 backdrop-blur md:p-4"
      aria-label="Send a message"
    >
      {previews.length > 0 ? (
        <div className="mb-3 flex flex-wrap gap-2">
          {previews.map((preview) =>
            preview.kind === "image" ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                key={preview.id}
                src={preview.url}
                alt={preview.name}
                className="border-border h-16 w-16 rounded-md border object-cover"
              />
            ) : (
              <div key={preview.id} className="border-border rounded-md border px-2 py-1 text-xs">
                {preview.name}
              </div>
            ),
          )}
        </div>
      ) : null}

      <div className="border-border bg-card focus-within:ring-ring rounded-xl border focus-within:ring-2">
        <Textarea
          ref={textareaRef}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Ask Novixa anything…"
          className="min-h-[72px] resize-none border-0 bg-transparent shadow-none focus-visible:ring-0"
          aria-label="Message"
        />
        <div className="flex items-center justify-between gap-2 px-2 pb-2">
          <div className="flex items-center gap-1">
            <input
              ref={fileInputRef}
              type="file"
              className="sr-only"
              accept="image/*,.pdf,.txt,.md,.csv,.json"
              multiple
              onChange={(event) => void onFilesSelected(event.target.files)}
            />
            <Button
              type="button"
              size="icon"
              variant="ghost"
              aria-label="Attach file"
              disabled={upload.isPending || send.isPending}
              onClick={() => fileInputRef.current?.click()}
            >
              {upload.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Paperclip className="h-4 w-4" />
              )}
            </Button>
            <Button
              type="button"
              size="icon"
              variant="ghost"
              aria-label="Attach image"
              disabled={upload.isPending || send.isPending}
              onClick={() => {
                if (fileInputRef.current) {
                  fileInputRef.current.accept = "image/*";
                  fileInputRef.current.click();
                  window.setTimeout(() => {
                    if (fileInputRef.current) {
                      fileInputRef.current.accept = "image/*,.pdf,.txt,.md,.csv,.json";
                    }
                  }, 0);
                }
              }}
            >
              <ImagePlus className="h-4 w-4" />
            </Button>
            <VoiceInputButton
              disabled={send.isPending}
              onTranscript={(text) => setDraft(draft ? `${draft} ${text}` : text)}
            />
          </div>

          <Button
            type="submit"
            size="sm"
            disabled={send.isPending || (!draft.trim() && previews.length === 0)}
          >
            {send.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
            ) : (
              <Send className="h-4 w-4" aria-hidden />
            )}
            Send
          </Button>
        </div>
      </div>
    </form>
  );
}
