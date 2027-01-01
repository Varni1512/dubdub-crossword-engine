import { useEffect, useRef, useState } from "react";
import Header from "./components/Header.jsx";
import PuzzleBoardPanel from "./components/PuzzleBoardPanel.jsx";
import PersonaPanel from "./components/PersonaPanel.jsx";
import ImprovementChart from "./components/ImprovementChart.jsx";
import PolicyLog from "./components/PolicyLog.jsx";
import { useCrosswordData } from "./hooks/useCrosswordData.js";
import { wordCells } from "./utils/crossword.js";

export default function App() {
  const { log, puzzles, error, dataSource } = useCrosswordData();
  const [activeId, setActiveId] = useState("final-3");
  const [mode, setMode] = useState("play");
  const [selectedWordId, setSelectedWordId] = useState(null);
  const [activeCellKey, setActiveCellKey] = useState(null);
  const [showSourcesInPlay, setShowSourcesInPlay] = useState(false);
  const [checked, setChecked] = useState(false);
  const [userInputs, setUserInputs] = useState({});
  const inputRefs = useRef({});

  const puzzle = puzzles[activeId];

  useEffect(() => {
    if (puzzle && !selectedWordId && puzzle.words?.[0]) {
      setSelectedWordId(puzzle.words[0].id);
    }
  }, [puzzle, selectedWordId]);

  const handleSelectPuzzle = (id) => {
    setActiveId(id);
    setSelectedWordId(puzzles[id]?.words?.[0]?.id || null);
    setActiveCellKey(null);
    setChecked(false);
  };

  const handleChangeMode = (nextMode) => {
    setMode(nextMode);
    setChecked(false);
  };

  const handleSelectCell = (cellKey, wordId) => {
    setActiveCellKey(cellKey);
    if (wordId) setSelectedWordId(wordId);
  };

  const handleSelectWord = (wordId) => {
    setSelectedWordId(wordId);
    if (mode === "play" && puzzle) {
      const w = puzzle.words.find((x) => x.id === wordId);
      if (w) {
        const cells = wordCells(w);
        const firstEmpty = cells.find((k) => !userInputs[`${puzzle.puzzle_id}:${k}`]);
        setActiveCellKey(firstEmpty || cells[0]);
      }
    }
  };

  const handleClearAll = () => {
    if (!puzzle) return;
    setUserInputs((prev) => {
      const next = { ...prev };
      Object.keys(next).forEach((k) => {
        if (k.startsWith(`${puzzle.puzzle_id}:`)) delete next[k];
      });
      return next;
    });
    setChecked(false);
  };

  let checkSummary = null;
  if (puzzle && checked && mode === "play") {
    let total = 0;
    let correct = 0;
    puzzle.grid.forEach((rowStr, r) => {
      rowStr.split("").forEach((ch, c) => {
        if (ch === "#") return;
        total++;
        if (userInputs[`${puzzle.puzzle_id}:${r},${c}`] === ch) correct++;
      });
    });
    checkSummary = { total, correct };
  }

  return (
    <div className="min-h-screen bg-[#f6f6f3] text-[#1f2933]">
      <Header
        log={log}
        puzzles={puzzles}
        activeId={activeId}
        dataSource={dataSource}
        onSelectPuzzle={handleSelectPuzzle}
      />

      <main className="max-w-[1180px] mx-auto px-5 py-6 pb-14">
        {error && (
          <div className="mb-4 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {puzzle && (
          <div className="grid grid-cols-1 lg:grid-cols-[430px_1fr] gap-5 items-start">
            <PuzzleBoardPanel
              puzzle={puzzle}
              mode={mode}
              selectedWordId={selectedWordId}
              activeCellKey={activeCellKey}
              userInputs={userInputs}
              checked={checked}
              checkSummary={checkSummary}
              showSourcesInPlay={showSourcesInPlay}
              inputRefs={inputRefs}
              onChangeMode={handleChangeMode}
              onSelectCell={handleSelectCell}
              onSelectWord={handleSelectWord}
              onInputChar={(uKey, ch) =>
                setUserInputs((prev) => ({ ...prev, [uKey]: ch }))
              }
              onClearCell={(uKey) =>
                setUserInputs((prev) => {
                  const next = { ...prev };
                  delete next[uKey];
                  return next;
                })
              }
              onCheck={() => setChecked(true)}
              onClearAll={handleClearAll}
              onToggleSources={setShowSourcesInPlay}
            />

            <PersonaPanel
              puzzle={puzzle}
              mode={mode}
              selectedWordId={selectedWordId}
              showSourcesInPlay={showSourcesInPlay}
              onTogglePersona={(persona) =>
                handleChangeMode(mode === persona ? "play" : persona)
              }
              onSelectWord={handleSelectWord}
            />
          </div>
        )}

        {log && (
          <div className="grid grid-cols-1 lg:grid-cols-[1.15fr_1fr] gap-5 mt-5">
            <ImprovementChart log={log} />
            <PolicyLog rounds={log.rounds} />
          </div>
        )}
      </main>
    </div>
  );
}
