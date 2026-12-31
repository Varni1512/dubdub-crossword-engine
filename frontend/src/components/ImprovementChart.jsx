export default function ImprovementChart({ log }) {
  const rows = [
    ...log.rounds.map((r) => ({
      id: r.puzzle_id,
      date: r.news_date,
      label: `R${r.round}`,
      pr: r.persona_results,
      ok: r.in_target_count,
    })),
    ...log.final_run.map((f, i) => ({
      id: f.puzzle_id,
      date: f.news_date,
      label: `F${i + 1}`,
      pr: f.persona_results,
      ok: f.in_target_count,
    })),
  ];

  const W = 540;
  const H = 220;
  const padL = 36;
  const padR = 16;
  const padT = 18;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const x = (i) => padL + (rows.length > 1 ? (i / (rows.length - 1)) * plotW : plotW / 2);
  const y = (v) => padT + plotH - (v / 8) * plotH;

  const series = [
    { key: "sports_fan", label: "Sports", color: "#1d4ed8" },
    { key: "entertainment_fan", label: "Entertainment", color: "#6d28d9" },
    { key: "current_affairs_fan", label: "Current affairs", color: "#b45309" },
  ];

  return (
    <section className="bg-white border border-[#dfdfd8] rounded-lg p-4 sm:p-5">
      <div className="flex items-center justify-between gap-2 mb-3">
        <h2 className="text-[15px] font-semibold">Self-Improvement Trajectory</h2>
        <span className="text-xs text-slate-500">Green band = target 5–6 solved</span>
      </div>

      <div className="w-full overflow-x-auto">
        <svg viewBox={`0 0 ${W} ${H}`} className="w-full max-w-[540px] block">
          <rect
            x={padL}
            y={y(6)}
            width={plotW}
            height={y(5) - y(6)}
            fill="#dcfce7"
            opacity="0.85"
          />
          {[0, 2, 4, 6, 8].map((v) => (
            <g key={v}>
              <line
                x1={padL}
                y1={y(v)}
                x2={W - padR}
                y2={y(v)}
                stroke="#e5e7eb"
                strokeWidth="1"
              />
              <text
                x={padL - 8}
                y={y(v) + 4}
                fontSize="11"
                textAnchor="end"
                fill="#52606d"
              >
                {v}
              </text>
            </g>
          ))}
          {rows.length === 8 && (
            <line
              x1={(x(4) + x(5)) / 2}
              y1={padT}
              x2={(x(4) + x(5)) / 2}
              y2={H - padB}
              stroke="#9ca3af"
              strokeDasharray="4 4"
            />
          )}
          {rows.map((r, i) => (
            <text
              key={r.id}
              x={x(i)}
              y={H - 12}
              fontSize="11"
              textAnchor="middle"
              fill="#52606d"
            >
              {r.label}
            </text>
          ))}
          {series.map((s) => (
            <g key={s.key}>
              <polyline
                fill="none"
                stroke={s.color}
                strokeWidth="2.2"
                points={rows.map((r, i) => `${x(i)},${y(r.pr[s.key].words_solved)}`).join(" ")}
              />
              {rows.map((r, i) => (
                <circle
                  key={`${s.key}-${r.id}`}
                  cx={x(i)}
                  cy={y(r.pr[s.key].words_solved)}
                  r="3.6"
                  fill={s.color}
                  stroke="#fff"
                  strokeWidth="1.2"
                />
              ))}
            </g>
          ))}
        </svg>
      </div>

      <div className="flex flex-wrap gap-4 mt-2 mb-4 text-xs text-slate-600">
        {series.map((s) => (
          <span key={s.key} className="inline-flex items-center gap-1.5">
            <span
              className="w-2.5 h-2.5 rounded-full inline-block"
              style={{ backgroundColor: s.color }}
            />
            {s.label}
          </span>
        ))}
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-[12.5px] border-collapse">
          <thead>
            <tr className="border-b border-[#dfdfd8] text-[11px] uppercase tracking-wide text-slate-500">
              <th className="text-left py-2 px-2">Puzzle</th>
              <th className="text-left py-2 px-2">Date</th>
              <th className="text-left py-2 px-2">Sports</th>
              <th className="text-left py-2 px-2">Ent</th>
              <th className="text-left py-2 px-2">CA</th>
              <th className="text-left py-2 px-2">In 5–6</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-b border-[#dfdfd8]">
                <td className="py-1.5 px-2 font-semibold">{r.id}</td>
                <td className="py-1.5 px-2 text-slate-600">{r.date}</td>
                {["sports_fan", "entertainment_fan", "current_affairs_fan"].map((pKey) => {
                  const s = r.pr[pKey];
                  const inBand = s.words_solved >= 5 && s.words_solved <= 6;
                  return (
                    <td
                      key={pKey}
                      className={`py-1.5 px-2 ${inBand ? "text-green-700 font-semibold" : ""}`}
                    >
                      {s.words_solved}/8{s.gave_up ? " *" : ""}
                    </td>
                  );
                })}
                <td className="py-1.5 px-2">{r.ok}/3</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="text-[11.5px] text-slate-500 mt-2">
          * Persona gave up after reaching its consecutive miss limit.
        </p>
      </div>
    </section>
  );
}
