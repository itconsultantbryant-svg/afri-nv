"use client";

import { useEffect, useState } from "react";
import { Download, ImageIcon, Loader2 } from "lucide-react";
import { PageHeader } from "@/components/shared/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  generateAiImage,
  generateCreativeImage,
  type CreativeInput,
  type CreativeKind,
} from "@/features/creative/api/creative-api";
import { useActiveOrganizationId } from "@/features/organizations/hooks/use-organizations";
import { cn } from "@/lib/utils/cn";
import { toast } from "sonner";

const KINDS: Array<{ id: CreativeKind; label: string; size: string }> = [
  { id: "flyer", label: "Flyer", size: "1080 × 1350" },
  { id: "postcard", label: "Postcard", size: "1200 × 800" },
  { id: "brochure", label: "Brochure", size: "A4 portrait" },
  { id: "square", label: "Square image", size: "1080 × 1080" },
];

const ACCENTS = ["#4f46e5", "#0f766e", "#b45309", "#be123c", "#1d4ed8", "#0f172a"];

export function CreativeStudio() {
  const organizationId = useActiveOrganizationId();
  const [form, setForm] = useState<CreativeInput>({
    kind: "flyer",
    title: "Grand opening this Friday",
    subtitle: "20% off everything",
    body: "Join us for fresh products, friendly service, and a thank-you gift for the first 50 customers.",
    contact: "Monrovia · +231 77 000 0000",
    brand: "Your Business",
    accent: "#4f46e5",
  });
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [mode, setMode] = useState<"design" | "ai">("design");
  const [prompt, setPrompt] = useState(
    "A bold grand-opening flyer for a neighborhood bakery, warm colors, clean layout",
  );
  const [aspectRatio, setAspectRatio] = useState("1:1");
  const [resolution, setResolution] = useState("1K");
  const [aiBusy, setAiBusy] = useState(false);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function update<K extends keyof CreativeInput>(key: K, value: CreativeInput[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function generateAi() {
    if (!organizationId) {
      toast.error("Select a workspace first.");
      return;
    }
    setAiBusy(true);
    try {
      const blob = await generateAiImage({ prompt, aspectRatio, resolution }, organizationId);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(URL.createObjectURL(blob));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Image generation failed");
    } finally {
      setAiBusy(false);
    }
  }

  async function generate() {
    if (!organizationId) {
      toast.error("Select a workspace first.");
      return;
    }
    setBusy(true);
    try {
      const blob = await generateCreativeImage(form, organizationId);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(URL.createObjectURL(blob));
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Image generation failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Creative Studio"
        description="Generate flyers, postcards, brochures, and square images in real time."
      />

      <div className="grid gap-6 lg:grid-cols-[0.85fr_1.15fr]">
        <section className="border-border bg-card space-y-4 rounded-xl border p-5">
          <div className="bg-muted grid grid-cols-2 gap-2 rounded-lg p-1">
            {(["design", "ai"] as const).map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setMode(item)}
                className={cn(
                  "rounded-md px-3 py-1.5 text-sm font-medium transition",
                  mode === item
                    ? "bg-card shadow-sm"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                {item === "design" ? "Design template" : "AI image"}
              </button>
            ))}
          </div>

          {mode === "design" ? (
            <>
              <div>
                <Label>Format</Label>
                <div className="mt-2 grid grid-cols-2 gap-2">
                  {KINDS.map((kind) => (
                    <button
                      key={kind.id}
                      type="button"
                      onClick={() => update("kind", kind.id)}
                      className={cn(
                        "rounded-lg border px-3 py-2 text-left text-sm transition",
                        form.kind === kind.id
                          ? "border-primary bg-accent font-semibold"
                          : "border-border hover:bg-muted",
                      )}
                    >
                      {kind.label}
                      <span className="text-muted-foreground block text-[11px]">{kind.size}</span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="creative-title">Headline</Label>
                <Input
                  id="creative-title"
                  value={form.title}
                  maxLength={160}
                  onChange={(event) => update("title", event.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="creative-subtitle">Subheadline</Label>
                <Input
                  id="creative-subtitle"
                  value={form.subtitle}
                  maxLength={200}
                  onChange={(event) => update("subtitle", event.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="creative-body">Details</Label>
                <Textarea
                  id="creative-body"
                  rows={4}
                  value={form.body}
                  maxLength={1200}
                  onChange={(event) => update("body", event.target.value)}
                />
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="creative-contact">Contact</Label>
                  <Input
                    id="creative-contact"
                    value={form.contact}
                    maxLength={120}
                    onChange={(event) => update("contact", event.target.value)}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="creative-brand">Brand</Label>
                  <Input
                    id="creative-brand"
                    value={form.brand}
                    maxLength={60}
                    onChange={(event) => update("brand", event.target.value)}
                  />
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="creative-accent">Accent color</Label>
                <div className="flex items-center gap-2">
                  <input
                    id="creative-accent"
                    type="color"
                    value={form.accent}
                    onChange={(event) => update("accent", event.target.value)}
                    className="border-border h-9 w-12 rounded border bg-transparent"
                  />
                  {ACCENTS.map((color) => (
                    <button
                      key={color}
                      type="button"
                      aria-label={`Use ${color}`}
                      onClick={() => update("accent", color)}
                      className="h-6 w-6 rounded-full border border-black/10"
                      style={{ backgroundColor: color }}
                    />
                  ))}
                </div>
              </div>
              <Button
                type="button"
                className="w-full"
                disabled={busy}
                onClick={() => void generate()}
              >
                {busy ? (
                  <>
                    <Loader2 className="animate-spin" aria-hidden />
                    Generating…
                  </>
                ) : (
                  <>
                    <ImageIcon aria-hidden />
                    Generate image
                  </>
                )}
              </Button>
            </>
          ) : (
            <>
              <div className="space-y-2">
                <Label htmlFor="ai-prompt">Prompt</Label>
                <Textarea
                  id="ai-prompt"
                  rows={5}
                  value={prompt}
                  maxLength={2000}
                  onChange={(event) => setPrompt(event.target.value)}
                  placeholder="Describe the flyer, postcard, or image you want"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-2">
                  <Label htmlFor="ai-aspect">Aspect ratio</Label>
                  <select
                    id="ai-aspect"
                    value={aspectRatio}
                    onChange={(event) => setAspectRatio(event.target.value)}
                    className="border-input bg-background flex h-10 w-full rounded-md border px-3 text-sm"
                  >
                    {["1:1", "4:5", "3:4", "9:16", "16:9", "3:2", "4:3"].map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="ai-resolution">Resolution</Label>
                  <select
                    id="ai-resolution"
                    value={resolution}
                    onChange={(event) => setResolution(event.target.value)}
                    className="border-input bg-background flex h-10 w-full rounded-md border px-3 text-sm"
                  >
                    {["1K", "1.5K", "2K", "4K"].map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <p className="text-muted-foreground text-xs">
                AI images are generated by an image model and may take up to a minute.
              </p>
              <Button
                type="button"
                className="w-full"
                disabled={aiBusy || !prompt.trim()}
                onClick={() => void generateAi()}
              >
                {aiBusy ? (
                  <>
                    <Loader2 className="animate-spin" aria-hidden />
                    Generating…
                  </>
                ) : (
                  <>
                    <ImageIcon aria-hidden />
                    Generate AI image
                  </>
                )}
              </Button>
            </>
          )}
        </section>

        <section className="border-border bg-card flex flex-col rounded-xl border p-5">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-display text-lg font-semibold">Preview</h2>
            {previewUrl ? (
              <Button asChild variant="outline" size="sm">
                <a href={previewUrl} download={`${form.kind}-${form.title.slice(0, 30)}.png`}>
                  <Download className="h-4 w-4" aria-hidden />
                  Download PNG
                </a>
              </Button>
            ) : null}
          </div>
          <div className="border-border bg-muted/40 mt-4 flex flex-1 items-center justify-center rounded-xl border border-dashed p-3">
            {previewUrl ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={previewUrl}
                alt={`${form.kind} preview`}
                className="max-h-[640px] w-auto rounded-lg shadow-sm"
              />
            ) : (
              <div className="text-muted-foreground flex flex-col items-center gap-2 p-10 text-center text-sm">
                <ImageIcon className="h-8 w-8" aria-hidden />
                Fill in the details and generate your first asset.
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
