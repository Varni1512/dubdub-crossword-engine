import CrosswordGrid from "./CrosswordGrid.jsx";
import { formatPuzzleId } from "../utils/crossword.js";

const MODES = [
  { id: "play", label: "Play" },
  { id: "solution", label: "Solution" },
  { id: "sports_fan", label: "Sports" },
  { id: "entertainment_fan", label: "Entertainment" },
  { id: "current_affairs_fan", label: "Current affairs" },
];

export default function PuzzleBoardPanel({
  puzzle,
  mode,
  selectedWordId,
  activeCellKey,
  userInputs,
  checked,
  checkSummary,
  showSourcesInPlay,
  inputRefs,
  onChangeMode,
  onSelectCell,
  onSelectWord,
  onInputChar,
  onClearCell,
  onCheck,
  onClearAll,
  onToggleSources,
}) {
  return (
    <section className="bg-white border border-[#dfdfd8] rounded-lg p-4 sm:p-5">
      <div className="flex items-start justify-between gap-3 mb-3">
        <div>
          <h2 className="text-[15px] font-semibold">
            {formatPuzzleId(puzzle.puzzle_id)}
          </h2>
          <p className="text-xs text-slate-500">News date: {puzzle.news_date}</p>
        </div>
        <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-green-50 text-green-700">
          8 words · 9×9
        </span>
      </div>

      <div className="flex flex-wrap gap-1.5 mb-3">
        {MODES.map((m) => (
          <button
            key={m.id}
            type="button"
            onClick={() => onChangeMode(m.id)}
            className={`px-2.5 py-1 rounded text-xs border cursor-pointer ${
              mode === m.id
                ? "bg-blue-50 border-blue-600 text-blue-700 font-semibold"
                : "bg-white border-[#c5c5bc] text-[#1f2933] hover:bg-[#f0f0ec]"
            }`}
          >
            {m.label}
          </button>
        ))}
      </div>

      <CrosswordGrid
        puzzle={puzzle}
        mode={mode}
        selectedWordId={selectedWordId}
        activeCellKey={activeCellKey}
        userInputs={userInputs}
        checked={checked}
        inputRefs={inputRefs}
        onSelectCell={onSelectCell}
        onSelectWord={onSelectWord}
        onInputChar={onInputChar}
        onClearCell={onClearCell}
      />

      {mode === "play" ? (
        <>
          <div className="flex flex-wrap items-center gap-2 mt-3">
            <button
              type="button"
              onClick={onCheck}
              className="px-2.5 py-1 text-xs rounded border border-[#c5c5bc] bg-white hover:bg-[#f0f0ec] cursor-pointer"
            >
              Check grid
            </button>
            <button
              type="button"
              onClick={onClearAll}
              className="px-2.5 py-1 text-xs rounded border border-[#c5c5bc] bg-white hover:bg-[#f0f0ec] cursor-pointer"
            >
              Clear
            </button>
            <label className="ml-auto inline-flex items-center gap-1.5 text-xs text-slate-600 cursor-pointer">
              <input
                type="checkbox"
                checked={showSourcesInPlay}
                onChange={(e) => onToggleSources(e.target.checked)}
              />
              Show news sources
            </label>
          </div>
          <p className="mt-2 text-xs text-slate-500">
            {checkSummary
              ? checkSummary.correct === checkSummary.total
                ? `Solved! All ${checkSummary.total}/${checkSummary.total} letters are correct.`
                : `Checked: ${checkSummary.correct}/${checkSummary.total} letters correct. Keep editing to update.`
              : "Single-click any box and type — cursor auto-advances. Click a crossing box twice to switch Across/Down."}
          </p>
        </>
      ) : (
        <p className="mt-2.5 text-xs text-slate-500">
          Click any clue or cell to highlight the word and inspect its news source.
        </p>
      )}
    </section>
  );
}
