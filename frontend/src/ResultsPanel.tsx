
import { useState } from "react";
import { UNCERTAIN_BELOW } from "./settings";
import type { ReadResult } from "./types";

type ResultsPanelProps = {
  result: ReadResult;
};

export function ResultsPanel({ result }: ResultsPanelProps) {
  const [copyMessage, setCopyMessage] = useState<string | null>(null);

  const uncertainCount = result.lines.filter(
    (line) => line.confidence < UNCERTAIN_BELOW
  ).length;

  if (result.lines.length === 0) {
    return (
      <section className="results">
        <h2>3. Result</h2>
        <p className="notice">
          No text was found in this photo. Try again with more light, hold the
          camera steady, and move closer to the text.
        </p>
      </section>
    );
  }

  async function handleCopy() {
    const text = result.lines.map((line) => line.text).join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopyMessage("Copied to the clipboard.");
    } catch {
      setCopyMessage(
        "Copying was blocked by the browser. Select the text and copy it by hand."
      );
    }
    setTimeout(() => setCopyMessage(null), 3000);
  }

  return (
    <section className="results">
      <h2>3. Result</h2>
      <p className="summary">
        {result.lines.length} lines found in {result.seconds} seconds
        {uncertainCount > 0 && ` (${uncertainCount} uncertain)`}.
      </p>
      <ul>
        {result.lines.map((line, index) => {
          const uncertain = line.confidence < UNCERTAIN_BELOW;
          return (
            <li key={index} className={uncertain ? "uncertain" : undefined}>
              <span className="line-text">{line.text}</span>
              <code className="confidence">
                {(line.confidence * 100).toFixed(0)}%
              </code>
              {uncertain && (
                <span className="badge">Uncertain: check this line</span>
              )}
            </li>
          );
        })}
      </ul>
      <div className="controls">
        <button className="primary" onClick={handleCopy}>
          Copy text
        </button>
      </div>
      {copyMessage && (
        <p className="hint" role="status">
          {copyMessage}
        </p>
      )}
    </section>
  );
}