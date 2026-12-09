
import { useEffect, useRef, useState, type ChangeEvent } from "react";
import "./App.css";
import { recognizeImage } from "./api";
import { captureFrame } from "./capture";
import { ResultsPanel } from "./ResultsPanel";
import type { AppStatus, ReadResult } from "./types";

type ImageSource = "camera" | "upload";

const STATUS_MESSAGES: Record<AppStatus, string> = {
  idle: "Choose a photo, or start the camera.",
  "camera-running": "Camera is on. Point it at the text and press Capture photo.",
  "image-captured": "Photo ready. Press Read text.",
  recognizing: "Reading the text… this usually takes a few seconds.",
  complete: "Done. Check the result below.",
  error: "Something went wrong.",
};

function describeCameraError(error: unknown): string {
  if (error instanceof DOMException) {
    switch (error.name) {
      case "NotAllowedError":
        return "Camera access was blocked. Allow the camera for this page (click the icon at the left of the address bar), then press Start camera again.";
      case "NotFoundError":
        return "No camera was found on this device.";
      case "NotReadableError":
        return "The camera could not be opened. Another app may be using it. Close that app and try again.";
      case "OverconstrainedError":
        return "This camera does not support the requested settings.";
      case "AbortError":
        return "The camera was interrupted before it could start. Please try again.";
    }
  }
  if (error instanceof TypeError) {
    return "The camera is not available on this page. Open the app at http://localhost:5173 or over https.";
  }
  return "The camera could not be started.";
}

function App() {
  const [status, setStatus] = useState<AppStatus>("idle");
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [imageSource, setImageSource] = useState<ImageSource | null>(null);
  const [result, setResult] = useState<ReadResult | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);

  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    };
  }, []);

  function releaseStream() {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }

  function stopCamera() {
    releaseStream();
    setStatus("idle");
  }

  function clearChosenImage() {
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }
    setFile(null);
    setPreviewUrl(null);
    setImageSource(null);
    setResult(null);
  }

  function handleClear() {
    releaseStream();
    clearChosenImage();
    setErrorMessage(null);
    setStatus("idle");
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  async function startCamera() {
    setErrorMessage(null);

    if (!navigator.mediaDevices) {
      setErrorMessage(
        "The camera is not available on this page. Open the app at http://localhost:5173 or over https."
      );
      setStatus("error");
      return;
    }

    releaseStream();
    clearChosenImage();
    setIsStarting(true);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });
      releaseStream();
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setStatus("camera-running");
    } catch (error) {
      setErrorMessage(describeCameraError(error));
      setStatus("error");
    } finally {
      setIsStarting(false);
    }
  }

  async function handleCapture() {
    const video = videoRef.current;
    if (!video || status !== "camera-running") return;

    try {
      const captured = await captureFrame(video);
      releaseStream();
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
      setFile(captured);
      setPreviewUrl(URL.createObjectURL(captured));
      setImageSource("camera");
      setResult(null);
      setErrorMessage(null);
      setStatus("image-captured");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "The photo could not be captured."
      );
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const chosen = event.target.files?.[0] ?? null;

    releaseStream();
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }

    setFile(chosen);
    setImageSource(chosen ? "upload" : null);
    setResult(null);
    setErrorMessage(null);

    if (chosen) {
      setPreviewUrl(URL.createObjectURL(chosen));
      setStatus("image-captured");
    } else {
      setPreviewUrl(null);
      setStatus("idle");
    }
  }

  async function handleReadText() {
    if (!file) return;

    setStatus("recognizing");
    setErrorMessage(null);

    try {
      const data = await recognizeImage(file);
      setResult(data);
      setStatus("complete");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Something went wrong."
      );
      setStatus("error");
    }
  }

  const cameraOn = status === "camera-running";
  const isReading = status === "recognizing";
  const hasSomethingToClear = Boolean(file || result || errorMessage || cameraOn);

      return (
    <main className="app">
      <header className="hero">
        <span className="tag">OCR prototype</span>
        <h1>Text Reader</h1>
        <p className="lead">
          Choose a photo or point your camera at a sign, and get the text back
          line by line.
        </p>
      </header>

      <p className="status" role="status">
        {isReading && <span className="spinner" aria-hidden="true" />}
        {STATUS_MESSAGES[status]}
      </p>

      <section className="card">
        <h2>1. Get an image</h2>

        <div className="field">
          <label htmlFor="photo-input">Choose a photo</label>
          <input
            id="photo-input"
            ref={fileInputRef}
            type="file"
            accept="image/*"
            onChange={handleFileChange}
            disabled={isReading}
          />
        </div>

        <div className="divider">
          <span>or use the camera</span>
        </div>

        <div className="controls">
          <button
            className="primary"
            onClick={startCamera}
            disabled={cameraOn || isStarting || isReading}
          >
            {isStarting ? "Waiting for permission…" : "Start camera"}
          </button>
          <button
            className="primary"
            onClick={handleCapture}
            disabled={!cameraOn}
          >
            Capture photo
          </button>
          <button onClick={stopCamera} disabled={!cameraOn}>
            Stop camera
          </button>
        </div>

        <video
          ref={videoRef}
          className={cameraOn ? "camera" : "camera hidden"}
          autoPlay
          playsInline
          muted
        />
      </section>

      <section className="card">
        <h2>2. Read the text</h2>

        {previewUrl ? (
          <>
            <img
              className="preview"
              src={previewUrl}
              alt={
                imageSource === "camera"
                  ? "The photo you captured"
                  : "The photo you chose"
              }
            />
            {file && (
              <p className="hint">
                Image size: <code>{(file.size / 1024).toFixed(0)} KB</code>
              </p>
            )}
          </>
        ) : (
          <div className="placeholder">Your photo will appear here.</div>
        )}

        <div className="controls actions">
          {imageSource === "camera" && (
            <button onClick={startCamera} disabled={isStarting || isReading}>
              Retake
            </button>
          )}
          <button
            className="primary"
            onClick={handleReadText}
            disabled={!file || isReading}
          >
            {isReading ? "Reading…" : "Read text"}
          </button>
          <button
            onClick={handleClear}
            disabled={!hasSomethingToClear || isReading}
          >
            Clear
          </button>
        </div>
      </section>

      {errorMessage && (
        <p className="error" role="alert">
          {errorMessage}
        </p>
      )}

      {result && <ResultsPanel result={result} />}
    </main>
  );
   
}

export default App;