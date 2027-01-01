import { formatPuzzleId } from "../utils/crossword.js";

const TRAINING_IDS = ["round-1", "round-2", "round-3", "round-4", "round-5"];
const FINAL_IDS = ["final-1", "final-2", "final-3"];

export default function Header({ log, puzzles, activeId, dataSource, onSelectPuzzle }) {
  const renderGroup = (label, ids, extraClass = "") => (
    <>
      <span
        className={`text-[11px] font-semibold uppercase tracking-wider text-slate-500 mr-1 ${extraClass}`}
      >
        {label}
      </span>
      {ids.map((id) =>
        puzzles[id] ? (
          <button
            key={id}
            type="button"
            onClick={() => onSelectPuzzle(id)}
            className={`px-2.5 py-1 rounded-md text-[13px] font-medium border cursor-pointer ${
              activeId === id
                ? "bg-[#1f2933] text-white border-[#1f2933]"
                : "bg-white text-[#1f2933] border-[#c5c5bc] hover:bg-[#f0f0ec]"
            }`}
          >
            {formatPuzzleId(id)}
          </button>
        ) : null
      )}
    </>
  );

  return (
    <header className="bg-white border-b border-[#dfdfd8] px-5 py-4">
      <div className="max-w-[1180px] mx-auto">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h1 className="text-[21px] font-semibold tracking-tight">
              News Crossword Engine
            </h1>
            <p className="text-[13px] text-slate-500">
              Self-improving creator agent &amp; 3-persona player simulation (target: 5–6 / 8 words solved)
            </p>
          </div>
          {log && (
            <div className="text-xs text-slate-500">
              5 training rounds + 3 unseen final days · Last date:{" "}
              {log.final_dates.slice(-1)[0]} ·{" "}
              {dataSource === "api" ? "Live API" : "Snapshot"}
              {log.ai_mode ? ` · ${log.ai_mode}` : ""}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5 mt-3.5">
          {renderGroup("Training", TRAINING_IDS)}
          {renderGroup("Final Run (Unseen)", FINAL_IDS, "ml-3")}
        </div>
      </div>
    </header>
  );
}
