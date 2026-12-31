import ClueList from "./ClueList.jsx";
import { PERSONA_LABEL } from "../utils/crossword.js";

export default function PersonaPanel({
  puzzle,
  mode,
  selectedWordId,
  showSourcesInPlay,
  onTogglePersona,
  onSelectWord,
}) {
  const topicCounts = puzzle.words.reduce(
    (acc, w) => ({ ...acc, [w.topic]: (acc[w.topic] || 0) + 1 }),
    { sports: 0, entertainment: 0, current_affairs: 0 }
  );

  return (
    <section className="bg-white border border-[#dfdfd8] rounded-lg p-4 sm:p-5">
      <div className="flex items-center justify-between gap-2 mb-3">
        <h2 className="text-[15px] font-semibold">Persona Results &amp; Clues</h2>
        <span className="text-xs text-slate-500">
          Sports: {topicCounts.sports} · Ent: {topicCounts.entertainment} · CA:{" "}
          {topicCounts.current_affairs}
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 mb-3.5">
        {puzzle.plays.map((pl) => {
          const inBand = pl.words_solved >= 5 && pl.words_solved <= 6;
          const scoreColor = inBand
            ? "text-green-700"
            : pl.words_solved < 4
            ? "text-red-700"
            : "text-amber-700";

          return (
            <button
              type="button"
              key={pl.persona}
              onClick={() => onTogglePersona(pl.persona)}
              className={`text-left border rounded-md px-3 py-2.5 cursor-pointer ${
                mode === pl.persona
                  ? "border-blue-600 bg-blue-50"
                  : "border-[#dfdfd8] bg-[#fafaf8] hover:bg-[#f0f0ec]"
              }`}
            >
              <div className="text-xs font-semibold text-[#1f2933]">
                {PERSONA_LABEL[pl.persona]}
              </div>
              <div className={`text-xl font-bold mt-0.5 ${scoreColor}`}>
                {pl.words_solved}/8
              </div>
              <div className="text-[11.5px] text-slate-500 mt-0.5">
                {pl.gave_up ? (
                  <span className="px-1.5 py-0.5 rounded bg-red-50 text-red-700 font-semibold">
                    Gave up
                  </span>
                ) : (
                  <span className="px-1.5 py-0.5 rounded bg-green-50 text-green-700 font-semibold">
                    Finished
                  </span>
                )}{" "}
                · {pl.attempts.length} tries
              </div>
            </button>
          );
        })}
      </div>

      <ClueList
        puzzle={puzzle}
        mode={mode}
        selectedWordId={selectedWordId}
        showSourcesInPlay={showSourcesInPlay}
        onSelectWord={onSelectWord}
      />
    </section>
  );
}
