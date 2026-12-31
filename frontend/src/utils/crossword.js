export const PUZZLE_IDS = [
  "round-1",
  "round-2",
  "round-3",
  "round-4",
  "round-5",
  "final-1",
  "final-2",
  "final-3",
];

export const PERSONA_LABEL = {
  sports_fan: "Sports fan",
  entertainment_fan: "Entertainment fan",
  current_affairs_fan: "Current affairs fan",
};

export const TOPIC_META = {
  sports: { label: "Sports", cls: "bg-blue-50 text-blue-700" },
  entertainment: { label: "Entertainment", cls: "bg-violet-50 text-violet-700" },
  current_affairs: { label: "Current affairs", cls: "bg-amber-50 text-amber-800" },
};

export function wordCells(word) {
  const cells = [];
  const dr = word.direction === "down" ? 1 : 0;
  const dc = word.direction === "across" ? 1 : 0;
  for (let i = 0; i < word.answer.length; i++) {
    cells.push(`${word.row - 1 + dr * i},${word.col - 1 + dc * i}`);
  }
  return cells;
}

export function formatPuzzleId(id) {
  return id.replace("-", " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
