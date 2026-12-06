interface Props {
  url: string;
  setUrl: (value: string) => void;
  onFind: (value: string) => void;
  error: string;
  busy: boolean;
}

export default function Hero({ url, setUrl, onFind, error, busy }: Props) {
  return (
    <section id="finder" className="hero" aria-labelledby="finder-title">
      <div className="intro">
        <h1 id="finder-title">Find a related<br /><em>practice problem.</em></h1>
        <p>Start with a Codeforces or LeetCode problem. Find earlier parts, later editions, and problems that use the same techniques.</p>
        <form onSubmit={e => { e.preventDefault(); if (url.trim()) onFind(url); }}>
          <label htmlFor="problem-url">Problem link</label>
          <div className="input-action">
            <input id="problem-url" type="text" inputMode="url" value={url} onChange={e => setUrl(e.target.value)} placeholder="Paste a problem URL" spellCheck={false} autoComplete="off" required aria-describedby={error ? "finder-error" : undefined} />
            <button className="primary" disabled={busy} type="submit">{busy ? "Finding…" : "Find matches"} <span aria-hidden="true">→</span></button>
          </div>
          {error && <p id="finder-error" className="error" role="alert">{error}</p>}
        </form>
        <div className="examples"><span>Try</span><button onClick={() => onFind("https://leetcode.com/problems/course-schedule-ii/")}>Course Schedule II</button><span aria-hidden="true">·</span><button onClick={() => onFind("https://codeforces.com/contest/580/problem/C")}>Kefa and Park</button></div>
      </div>
      <figure className="plate">
        <img src="/bridge-engraving.webp" alt="An engraved suspension bridge spanning a rocky gorge." width="1300" height="867" fetchPriority="high" />
        <figcaption><span>Explore a series</span><button onClick={() => onFind("https://leetcode.com/problems/word-break-ii/")}>Word Break II <span aria-hidden="true">→</span></button></figcaption>
      </figure>
    </section>
  );
}
