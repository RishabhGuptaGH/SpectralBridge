import { useEffect, useState } from "react";
import { api, type ProblemOut, type StatsOut } from "../api";
import { platformLabel } from "../utils";

export default function Explore({ stats, onFind }: { stats: StatsOut | null; onFind: (url: string) => void }) {
  const [query, setQuery] = useState("");
  const [revision, setRevision] = useState(0);
  const [rows, setRows] = useState<ProblemOut[]>([]);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  useEffect(() => {
    let active = true;
    const q = query.trim();
    setStatus("loading");
    const timer = window.setTimeout(async () => {
      try {
        const next = q ? await api.search(q, 12) : await api.random(5);
        if (active) { setRows(next); setStatus("ready"); }
      } catch {
        if (active) setStatus("error");
      }
    }, q ? 200 : 0);
    return () => { active = false; clearTimeout(timer); };
  }, [query, revision]);

  return (
    <section className="library" id="library" aria-labelledby="library-title">
      <div className="section-head">
        <div><h2 id="library-title">Problem library</h2>
        <p>{stats ? `${stats.total.toLocaleString()} indexed problems` : "Browse indexed problems"} across Codeforces and LeetCode.</p></div>
        <div className="library-controls">
          <label className="search"><span className="glass" aria-hidden="true" /><input type="search" value={query} onChange={e => setQuery(e.target.value)} aria-label="Search the problem library" placeholder="Search by title or ID" /></label>
          {!query.trim() && <button className="outlined" onClick={() => setRevision(n => n + 1)}>Shuffle <span aria-hidden="true">⟳</span></button>}
        </div>
      </div>
      <div aria-live="polite" aria-busy={status === "loading"}>
        {status === "loading" && <p className="empty">Loading problems…</p>}
        {status === "error" && <p className="empty">The library couldn’t load. <button className="text-button" onClick={() => setRevision(n => n + 1)}>Retry</button></p>}
        {status === "ready" && !rows.length && <p className="empty">No problems match “{query}”. <button className="text-button" onClick={() => setQuery("")}>Clear search</button></p>}
        {status === "ready" && rows.length > 0 && <table>
          <thead><tr><th scope="col">Problem</th><th scope="col">Source</th><th scope="col">Level</th><th scope="col"><span className="sr-only">Find related problems</span></th></tr></thead>
          <tbody>{rows.map(row => <tr key={row.id}>
            <td><a className="problem-title" href={row.url} target="_blank" rel="noreferrer">{row.title} <span className="external" aria-hidden="true">↗</span></a><small>{row.tags.slice(0, 3).join(" · ")}</small></td>
            <td>{platformLabel(row.platform)}</td><td>{row.difficulty}</td>
            <td><button className="row-find" onClick={() => onFind(row.url)} aria-label={`Find matches for ${row.title}`}>Match <span aria-hidden="true">→</span></button></td>
          </tr>)}</tbody>
        </table>}
      </div>
    </section>
  );
}
