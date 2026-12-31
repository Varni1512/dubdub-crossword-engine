import { useEffect, useState } from "react";
import { PUZZLE_IDS } from "../utils/crossword.js";

export function useCrosswordData() {
  const [log, setLog] = useState(null);
  const [puzzles, setPuzzles] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const logRes = await fetch("/output/improvement_log.json");
        if (!logRes.ok) {
          throw new Error(
            "Could not load /output/improvement_log.json. Run `python3 backend/run.py` first."
          );
        }
        const logData = await logRes.json();

        const entries = await Promise.all(
          PUZZLE_IDS.map(async (id) => {
            const res = await fetch(`/output/${id}.json`);
            return res.ok ? [id, await res.json()] : null;
          })
        );

        if (cancelled) return;
        setLog(logData);
        setPuzzles(Object.fromEntries(entries.filter(Boolean)));
      } catch (err) {
        if (!cancelled) setError(err.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  return { log, puzzles, error, loading };
}
