import { FormEvent, useState } from "react";
import { ApiError, api, type HypothesisFamily, type HypothesisResponse } from "../api";
import FormField from "./FormField";

// "Try a hypothesis": a K4 key checked against the four known words
// (POST /api/k4/hypothesis). Open to visitors; the server rate-limits it.
export default function HypothesisPanel() {
  const [family, setFamily] = useState<HypothesisFamily>("vigenere");
  const [key, setKey] = useState("");
  const [result, setResult] = useState<HypothesisResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      setResult(await api.checkHypothesis(family, key.trim()));
    } catch (err) {
      setError(err instanceof ApiError ? `[${err.status}] ${err.message}` : String(err));
    } finally {
      setBusy(false);
    }
  }

  const words = result ? Object.keys(result.crib_verdict).length : 0;

  return (
    <form onSubmit={onSubmit}>
      <div className="row">
        <FormField label="Family" style={{ minWidth: 110 }}>
          <select value={family} onChange={(e) => setFamily(e.target.value as HypothesisFamily)}>
            <option value="vigenere">Vigenère</option>
            <option value="beaufort">Beaufort</option>
          </select>
        </FormField>
        <FormField label="Key" style={{ flex: 1, minWidth: 160 }}>
          <input value={key} onChange={(e) => setKey(e.target.value)} placeholder="BERLINCLOCK" maxLength={97} />
        </FormField>
      </div>
      <button type="submit" disabled={busy || !/[A-Za-z]/.test(key)}>
        {busy ? "Checking…" : "Try it on K4"}
      </button>
      {error && <div className="result error">{error}</div>}
      {result && (
        <>
          <p>
            <b>
              {result.hit_count} of {words}
            </b>{" "}
            known words in place:{" "}
            {Object.entries(result.crib_verdict)
              .map(([word, hit]) => `${hit ? "✓" : "✗"} ${word}`)
              .join(" · ")}
          </p>
          <div className="result plaintext">{result.plaintext}</div>
        </>
      )}
    </form>
  );
}
