export default function PolicyLog({ rounds }) {
  return (
    <section className="bg-white border border-[#dfdfd8] rounded-lg p-4 sm:p-5">
      <div className="flex items-center justify-between gap-2 mb-3">
        <h2 className="text-[15px] font-semibold">Creator Policy Changes</h2>
        <span className="text-xs text-slate-500">Automatic updates after each round</span>
      </div>

      <div className="flex flex-col gap-2.5">
        {rounds.map((r) => {
          const tc = r.topic_counts;
          return (
            <div
              key={r.round}
              className="border-l-[3px] border-[#c5c5bc] bg-[#fafaf8] rounded-r-md px-3 py-2 text-[12.5px]"
            >
              <div className="font-semibold text-[#1f2933]">
                After Round {r.round} ({r.news_date}){" "}
                <span className="font-normal text-slate-500">
                  · mix S:{tc.sports} E:{tc.entertainment} C:{tc.current_affairs}
                </span>
              </div>
              <ul className="list-disc ml-4 mt-1 space-y-0.5 text-slate-600">
                {r.changes.map((ch, idx) => (
                  <li key={idx}>{ch}</li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </section>
  );
}
