import type { RecommendResponse } from "../api";
import { platformLabel } from "../utils";

export default function Results({ data }: { data: RecommendResponse }) {
  const { target, recommendations, note } = data;
  return <>
    <div className="section-head"><div><h2 id="matches-title">Your matches</h2>
      <p>Starting from <a className="inline-link" href={target.url} target="_blank" rel="noreferrer">{target.title} ↗</a> · {platformLabel(target.platform)} · {target.difficulty}</p>
    </div></div>
    <ol className="match-list">{recommendations.map((r, index) => {
      const shared = r.tags.filter(tag => target.tags.includes(tag));
      const delta = r.rating !== null && target.rating !== null ? r.rating - target.rating : null;
      const level = delta === null ? r.difficulty : delta === 0 ? "Same rating" : `${Math.abs(delta)} pts ${delta > 0 ? "higher" : "lower"}`;
      return <li key={r.id}>
        <div className="match-meta"><span>{String(index + 1).padStart(2, "0")}</span><span>{r.reason === "same-series" ? "Same series" : r.reason === "bridge" ? "Easier practice" : "Related practice"}</span></div>
        <h3><a href={r.url} target="_blank" rel="noreferrer">{r.title} <span aria-hidden="true">↗</span></a></h3>
        <p>{(shared.length ? shared : r.tags).slice(0, 4).map(tag => tag.replace(/-/g, " ")).join(" · ")}</p>
        <small>{platformLabel(r.platform)} · {r.difficulty} · {level}</small>
      </li>;
    })}</ol>
    {note && <p>{note}</p>}
  </>;
}
