import { useEffect, useState } from "react";
import { PUZZLE_IDS } from "../utils/crossword.js";

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");

export function useCrosswordData() {
  const [log, setLog] = useState(null);
  const [puzzles, setPuzzles] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [dataSource, setDataSource] = useState("static");

  useEffect(() => {
    let cancelled = false;

    async function loadFromApi() {
      const [logRes, puzzlesRes] = await Promise.all([
        fetch(`${API_BASE}/api/log`),
        fetch(`${API_BASE}/api/puzzles`),
      ]);
      if (!logRes.ok || !puzzlesRes.ok) {
        throw new Error("Backend API unavailable");
      }
      const [logData, puzzlesData] = await Promise.all([
        logRes.json(),
        puzzlesRes.json(),
      ]);
      return { logData, puzzlesData, source: "api" };
    }

    async function loadFromStatic() {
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
      return {
        logData,
        puzzlesData: Object.fromEntries(entries.filter(Boolean)),
        source: "static",
      };
    }

    async function load() {
      try {
        let result;
        if (API_BASE) {
          try {
            result = await loadFromApi();
          } catch {
            result = await loadFromStatic();
          }
        } else {
          result = await loadFromStatic();
        }
        if (cancelled) return;
        setLog(result.logData);
        setPuzzles(result.puzzlesData);
        setDataSource(result.source);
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

  return { log, puzzles, error, loading, dataSource };
}
