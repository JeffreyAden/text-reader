import { REQUEST_TIMEOUT_MS } from "./settings";
import type { ReadResult } from "./types";

const API_URL = "http://127.0.0.1:8000";

export async function recognizeImage(blob: Blob): Promise<ReadResult> {
  const formData = new FormData();
  const filename = blob instanceof File ? blob.name : "capture.jpg";
  formData.append("file", blob, filename);

  let response: Response;
  try {
    response = await fetch(`${API_URL}/read`, {
      method: "POST",
      body: formData,
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "TimeoutError") {
      throw new Error(
        "Reading took too long, so it was stopped. Please try again."
      );
    }
    throw new Error(
      "Can't reach the text-reading service. Make sure the backend is running (see the README), then try again."
    );
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : null;
    throw new Error(
      detail ??
        `The server had a problem reading this photo (error ${response.status}).`
    );
  }

  return (await response.json()) as ReadResult;
}