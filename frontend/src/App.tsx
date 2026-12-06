import { useEffect, useRef, useState } from "react";
import { api, ApiError, type RecommendResponse, type StatsOut } from "./api";
import Hero from "./components/Hero";
import Explore from "./components/Explore";
import Results from "./components/Results";
import HowItWorks from "./components/HowItWorks";

export default function App() {
  const [stats, setStats] = useState<StatsOut | null>(null);
  const [url, setUrl] = useState("");
  const [data, setData] = useState<RecommendResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const results = useRef<HTMLElement>(null);
  const request = useRef(0);

  useEffect(() => { api.stats().then(setStats).catch(() => {}); }, []);
  useEffect(() => {
    if (data) {
      results.current?.focus({ preventScroll: true });
      results.current?.scrollIntoView({ block: "start" });
    }
  }, [data]);

  async function find(value: string) {
    const current = ++request.current;
    setUrl(value);
    setBusy(true);
    setError("");
    setData(null);
    try {
      const response = await api.recommend(value.trim());
      if (current === request.current) setData(response);
    } catch (e) {
      if (current !== request.current) return;
      setError(e instanceof ApiError && e.status === 400
        ? "Enter a Codeforces or LeetCode problem link."
        : e instanceof ApiError && e.status === 404
        ? "We couldn’t find that problem. Search the library below for another starting point."
        : "The finder couldn’t reach the index. Try your link again.");
      document.getElementById("problem-url")?.focus();
    } finally {
      if (current === request.current) setBusy(false);
    }
  }

  return (
    <>
      <a href="#finder" className="skip">Skip to problem finder</a>
      <header className="masthead"><div className="wrap mast-inner">
        <a href="#finder" className="brand"><img src="/bridge.svg" alt="" />SpectralBridge</a>
        <nav aria-label="Main navigation"><a href="#finder">Finder</a><a href="#library">Library</a><a href="#method">Method</a></nav>
      </div></header>
      <main className="wrap">
        <Hero url={url} setUrl={setUrl} onFind={find} busy={busy} error={error} />
        {busy && <div className="waiting" role="status">Finding related problems…</div>}
        {data && <section className="matches" ref={results} tabIndex={-1} aria-labelledby="matches-title"><Results data={data} /></section>}
        <Explore stats={stats} onFind={find} />
        <HowItWorks stats={stats} />
      </main>
      <footer className="wrap end"><a href="#finder" className="brand"><img src="/bridge.svg" alt="" />SpectralBridge</a><a href="#finder">Back to finder ↑</a></footer>
    </>
  );
}
