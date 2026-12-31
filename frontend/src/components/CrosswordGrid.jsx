import { useEffect, useMemo } from "react";
import { wordCells } from "../utils/crossword.js";

export default function CrosswordGrid({
  puzzle,
  mode,
  selectedWordId,
  activeCellKey,
  userInputs,
  checked,
  inputRefs,
  onSelectCell,
  onSelectWord,
  onInputChar,
  onClearCell,
}) {
  const startNums = useMemo(() => {
    const map = {};
    puzzle.words.forEach((w) => {
      map[`${w.row - 1},${w.col - 1}`] = parseInt(w.id, 10);
    });
    return map;
  }, [puzzle]);

  const selectedSet = useMemo(() => {
    const w = puzzle.words.find((x) => x.id === selectedWordId);
    return new Set(w ? wordCells(w) : []);
  }, [puzzle, selectedWordId]);

  const overlay = useMemo(() => {
    if (mode === "play" || mode === "solution") return {};
    const play = puzzle.plays.find((pl) => pl.persona === mode);
    if (!play) return {};
    const byId = Object.fromEntries(puzzle.words.map((w) => [w.id, w]));
    const map = {};
    play.attempts.forEach((att) => {
      const w = byId[att.word];
      if (!w) return;
      const isCorrect = att.guess === w.answer;
      const status = isCorrect ? "correct" : att.guess ? "wrong" : "blank";
      wordCells(w).forEach((ck, idx) => {
        if (map[ck]?.status === "correct") return;
        map[ck] = { status, ch: att.guess ? att.guess[idx] || "" : "·" };
      });
    });
    return map;
  }, [puzzle, mode]);

  useEffect(() => {
    if (mode === "play" && activeCellKey) {
      const el = inputRefs.current[activeCellKey];
      if (el && document.activeElement !== el) {
        el.focus();
        el.select();
      }
    }
  }, [mode, activeCellKey, inputRefs]);

  const moveInWord = (key, delta) => {
    const w = puzzle.words.find((x) => x.id === selectedWordId);
    if (!w) return;
    const cells = wordCells(w);
    const idx = cells.indexOf(key);
    const next = idx + delta;
    if (idx !== -1 && next >= 0 && next < cells.length) {
      onSelectCell(cells[next], w.id);
    }
  };

  const moveByArrow = (key, dr, dc) => {
    const [r, c] = key.split(",").map(Number);
    let nr = r + dr;
    let nc = c + dc;
    while (nr >= 0 && nr < 9 && nc >= 0 && nc < 9) {
      if (puzzle.grid[nr][nc] !== "#") {
        const nk = `${nr},${nc}`;
        const hit = puzzle.words.find((w) => wordCells(w).includes(nk));
        onSelectCell(nk, hit ? hit.id : selectedWordId);
        return;
      }
      nr += dr;
      nc += dc;
    }
  };

  const handleCellMouseDown = (key) => {
    const wordsHere = puzzle.words.filter((w) => wordCells(w).includes(key));
    if (!wordsHere.length) return;
    if (mode === "play" && activeCellKey === key && wordsHere.length > 1) {
      const idx = wordsHere.findIndex((w) => w.id === selectedWordId);
      onSelectCell(key, wordsHere[(idx + 1) % wordsHere.length].id);
    } else if (!wordsHere.some((w) => w.id === selectedWordId)) {
      onSelectCell(key, wordsHere[0].id);
    } else {
      onSelectCell(key, selectedWordId);
    }
  };

  return (
    <div className="grid grid-cols-9 gap-[2px] bg-[#2c343d] border-2 border-[#2c343d] rounded aspect-square w-full select-none">
      {puzzle.grid.map((rowStr, r) =>
        rowStr.split("").map((ch, c) => {
          const key = `${r},${c}`;
          if (ch === "#") {
            return <div key={key} className="bg-[#2c343d]" />;
          }

          const uKey = `${puzzle.puzzle_id}:${key}`;
          const val = userInputs[uKey] || "";
          const ov = overlay[key];

          let cellBg = "bg-white";
          let textColor = "text-[#1f2933]";
          if (mode === "play") {
            if (checked && val) {
              if (val === ch) {
                cellBg = "bg-green-50";
                textColor = "text-green-700";
              } else {
                cellBg = "bg-red-50";
                textColor = "text-red-700";
              }
            } else if (activeCellKey === key) {
              cellBg = "bg-blue-100 ring-2 ring-inset ring-blue-600";
            } else if (selectedSet.has(key)) {
              cellBg = "bg-blue-50";
            }
          } else if (ov) {
            if (ov.status === "correct") {
              cellBg = "bg-green-50";
              textColor = "text-green-700";
            } else if (ov.status === "wrong") {
              cellBg = "bg-red-50";
              textColor = "text-red-700";
            } else {
              cellBg = "bg-gray-100";
              textColor = "text-gray-500";
            }
          } else if (selectedSet.has(key)) {
            cellBg = "bg-blue-50";
          }

          return (
            <div
              key={key}
              onClick={() => {
                if (mode !== "play") {
                  const hit = puzzle.words.find((w) => wordCells(w).includes(key));
                  if (hit) onSelectWord(hit.id);
                }
              }}
              className={`relative flex items-center justify-center font-bold text-base sm:text-lg ${cellBg} ${textColor} ${
                mode === "play" ? "" : "cursor-pointer"
              }`}
            >
              {startNums[key] && (
                <span className="absolute top-[2px] left-[3px] text-[9px] font-semibold text-slate-500 leading-none pointer-events-none">
                  {startNums[key]}
                </span>
              )}

              {mode === "play" ? (
                <input
                  ref={(el) => {
                    if (el) inputRefs.current[key] = el;
                  }}
                  type="text"
                  maxLength={1}
                  autoComplete="off"
                  spellCheck={false}
                  value={val}
                  onMouseDown={() => handleCellMouseDown(key)}
                  onFocus={() => {
                    const wordsHere = puzzle.words.filter((w) => wordCells(w).includes(key));
                    if (wordsHere.length && !wordsHere.some((w) => w.id === selectedWordId)) {
                      onSelectCell(key, wordsHere[0].id);
                    }
                  }}
                  onChange={(e) => {
                    const next = e.target.value.toUpperCase().replace(/[^A-Z]/g, "").slice(-1);
                    if (next) {
                      onInputChar(uKey, next);
                      moveInWord(key, 1);
                    } else {
                      onClearCell(uKey);
                    }
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Backspace") {
                      if (val) {
                        onClearCell(uKey);
                      } else {
                        moveInWord(key, -1);
                      }
                      e.preventDefault();
                    } else if (e.key === "ArrowRight") {
                      moveByArrow(key, 0, 1);
                      e.preventDefault();
                    } else if (e.key === "ArrowLeft") {
                      moveByArrow(key, 0, -1);
                      e.preventDefault();
                    } else if (e.key === "ArrowDown") {
                      moveByArrow(key, 1, 0);
                      e.preventDefault();
                    } else if (e.key === "ArrowUp") {
                      moveByArrow(key, -1, 0);
                      e.preventDefault();
                    }
                  }}
                  className="w-full h-full bg-transparent text-center font-bold uppercase outline-none caret-blue-600"
                />
              ) : (
                <span>{ov ? ov.ch : mode === "solution" ? ch : ""}</span>
              )}
            </div>
          );
        })
      )}
    </div>
  );
}
