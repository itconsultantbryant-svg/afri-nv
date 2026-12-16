import { API_URL } from "@/lib/constants";
import { getAccessToken } from "@/lib/api/client";

export type CreativeKind = "flyer" | "postcard" | "brochure" | "square";

export type CreativeInput = {
  kind: CreativeKind;
  title: string;
  subtitle: string;
  body: string;
  contact: string;
  brand: string;
  accent: string;
};

/** Render a flyer/postcard/brochure/square PNG through the API. */
export async function generateCreativeImage(
  input: CreativeInput,
  organizationId: string,
): Promise<Blob> {
  const response = await fetch(`${API_URL.replace(/\/$/, "")}/exports/image/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getAccessToken() ?? ""}`,
    },
    body: JSON.stringify({ organization_id: organizationId, ...input }),
  });
  if (!response.ok) {
    throw new Error("The image could not be generated. Try shorter text.");
  }
  return response.blob();
}
