import { API_URL } from "@/lib/constants";
import { getAccessToken } from "@/lib/api/client";

export type ExportFormat = "pdf" | "docx" | "pptx";

export type ExportSlide = { title: string; bullets: string[] };

export type ExportPayload = {
  title: string;
  content: string;
  format: ExportFormat;
  slides?: ExportSlide[];
};

/** Request a generated file and download it via the browser. */
export async function downloadExport(
  payload: ExportPayload,
  organizationId: string,
): Promise<void> {
  const base = API_URL.replace(/\/$/, "");
  const response = await fetch(`${base}/exports/file/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getAccessToken() ?? ""}`,
    },
    body: JSON.stringify({
      organization_id: organizationId,
      title: payload.title,
      content: payload.content,
      format: payload.format,
      slides: payload.slides,
    }),
  });
  if (!response.ok) {
    throw new Error("The export could not be generated.");
  }
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const filename = /filename="([^"]+)"/.exec(disposition)?.[1] ?? `novixa-export.${payload.format}`;
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
