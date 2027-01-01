"use client";

import { useEffect, useRef, useState } from "react";
import { Loader2, Mic, Square } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { transcribeVoice } from "@/features/assistant/api/assistant-api";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { useOrganizationsStore } from "@/features/organizations/stores/organizations-store";
import { getErrorMessage } from "@/lib/api/errors";
import { cn } from "@/lib/utils/cn";

const MAX_RECORDING_MS = 60_000;

function pickMimeType(): string | undefined {
  if (typeof MediaRecorder === "undefined") return undefined;
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
  return candidates.find((mine) => MediaRecorder.isTypeSupported(mine));
}

/**
 * Records the user's voice, transcribes it server-side (speech-to-text
 * model with automatic fallback), and hands the transcript to the parent.
 */
export function VoiceInputButton({
  onTranscript,
  disabled,
  className,
}: {
  onTranscript: (text: string) => void;
  disabled?: boolean;
  className?: string;
}) {
  const storeOrgId = useOrganizationsStore((s) => s.activeOrganizationId);
  const authOrgId = useAuthStore((s) => s.organization?.id ?? null);
  const orgId = storeOrgId ?? authOrgId;

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const stopTimerRef = useRef<number | null>(null);
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [supported, setSupported] = useState(false);

  useEffect(() => {
    setSupported(
      typeof navigator !== "undefined" &&
        Boolean(navigator.mediaDevices?.getUserMedia) &&
        typeof MediaRecorder !== "undefined",
    );
    return () => {
      if (stopTimerRef.current) window.clearTimeout(stopTimerRef.current);
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  async function startRecording() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mimeType = pickMimeType();
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = () => {
        if (stopTimerRef.current) window.clearTimeout(stopTimerRef.current);
        setRecording(false);
        streamRef.current?.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        const blob = new Blob(chunksRef.current, {
          type: mimeType ?? "audio/webm",
        });
        void handleRecording(blob);
      };
      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
      stopTimerRef.current = window.setTimeout(() => stopRecording(), MAX_RECORDING_MS);
    } catch {
      toast.error("Microphone access was denied. Allow microphone permission to use voice input.");
    }
  }

  function stopRecording() {
    if (recorderRef.current && recorderRef.current.state !== "inactive") {
      recorderRef.current.stop();
    }
  }

  async function handleRecording(blob: Blob) {
    if (!blob.size) return;
    setTranscribing(true);
    try {
      const { text } = await transcribeVoice(blob, orgId);
      if (!text.trim()) {
        toast.error("No speech detected in that recording. Try again closer to the microphone.");
        return;
      }
      onTranscript(text.trim());
    } catch (error) {
      toast.error(getErrorMessage(error));
    } finally {
      setTranscribing(false);
    }
  }

  if (!supported) return null;

  const busy = disabled || transcribing;

  return (
    <Button
      type="button"
      variant={recording ? "destructive" : "outline"}
      size="icon"
      className={cn("shrink-0", className)}
      disabled={busy}
      onClick={() => (recording ? stopRecording() : void startRecording())}
      aria-label={recording ? "Stop recording" : "Record voice message"}
      title={recording ? "Stop recording (max 60s)" : "Voice input — record, we transcribe it"}
    >
      {transcribing ? (
        <Loader2 className="h-4 w-4 animate-spin" />
      ) : recording ? (
        <Square className="h-4 w-4" />
      ) : (
        <Mic className="h-4 w-4" />
      )}
    </Button>
  );
}
