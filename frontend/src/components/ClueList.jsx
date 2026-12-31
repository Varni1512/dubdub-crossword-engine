import { TOPIC_META } from "../utils/crossword.js";

export default function ClueList({
  puzzle,
  mode,
  selectedWordId,
  showSourcesInPlay,
  onSelectWord,
}) {
  const activePlay =
    mode !== "play" && mode !== "solution"
      ? puzzle.plays.find((pl) => pl.persona === mode)
      : null;

  const attemptByWord = activePlay
    ? Object.fromEntries(activePlay.attempts.map((a, i) => [a.word, { ...a, step: i + 1 }]))
    : {};

  const showSource = mode !== "play" || showSourcesInPlay;

  return (
    <div className="flex flex-col gap-2 max-h-[470px] overflow-y-auto pr-1">
      {puzzle.words.map((w) => {
        const selected = w.id === selectedWordId;
        const topic = TOPIC_META[w.topic] || { label: w.topic, cls: "bg-slate-100 text-slate-700" };
        const att = attemptByWord[w.id];

        return (
          <button
            type="button"
            key={w.id}
            onClick={() => onSelectWord(w.id)}
            className={`w-full text-left border rounded-md px-3 py-2.5 transition-colors cursor-pointer ${
              selected
                ? "border-blue-500 bg-blue-50"
                : "border-[#dfdfd8] bg-white hover:bg-[#fafaf8]"
            }`}
          >
            <div className="flex items-center justify-between gap-2 mb-1">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-bold text-[13px] text-[#1f2933]">{w.id}</span>
                <span className={`text-[11px] font-semibold px-1.5 py-0.5 rounded ${topic.cls}`}>
                  {topic.label}
                </span>
                {mode === "solution" && (
                  <span className="text-[12.5px] font-semibold text-[#1f2933]">
                    · {w.answer}
                  </span>
                )}
              </div>

              <div>
                {att ? (
                  att.guess === w.answer ? (
                    <span className="text-[11px] font-semibold px-1.5 py-0.5 rounded bg-green-50 text-green-700">
                      #{att.step} ✓ {att.guess}
                    </span>
                  ) : att.guess ? (
                    <span className="text-[11px] font-semibold px-1.5 py-0.5 rounded bg-red-50 text-red-700">
                      #{att.step} ✗ {att.guess}
                    </span>
                  ) : (
                    <span className="text-[11px] font-semibold px-1.5 py-0.5 rounded bg-red-50 text-red-700">
                      #{att.step} Blank
                    </span>
                  )
                ) : activePlay ? (
                  <span className="text-[11.5px] text-slate-500">Not attempted</span>
                ) : (
                  <span className="text-[11.5px] text-slate-500">{w.answer.length} letters</span>
                )}
              </div>
            </div>

            <div className="text-[13px] text-[#1f2933] leading-snug">{w.clue}</div>

            {showSource && (
              <div
                className="mt-1 text-[11.5px] text-slate-500"
                onClick={(e) => e.stopPropagation()}
              >
                Source:{" "}
                <a
                  href={w.source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-blue-600 hover:underline"
                >
                  {w.source.title}
                </a>{" "}
                ({w.source.published_date})
              </div>
            )}
          </button>
        );
      })}
    </div>
  );
}
