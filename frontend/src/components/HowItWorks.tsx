import type { StatsOut } from "../api";

export default function HowItWorks({ stats }: { stats: StatsOut | null }) {
  return <section id="method" className="method"><h2>How matching works</h2>
    <details><summary>How are the three problems chosen?</summary><p>The finder looks for editions in the same series first, favoring earlier parts. For other matches, it combines similarity in problem text, connections in the problem graph, and shared algorithm tags. It favors problems rated 100–300 points easier and includes both platforms when available.</p></details>
    <details><summary>How do platform ratings compare?</summary><p>Codeforces uses its numeric ratings. SpectralBridge maps LeetCode’s Easy, Medium, and Hard levels to 900, 1500, and 2100 respectively. A higher-rated sequel can still appear as a series match.</p></details>
    {stats && <details><summary>What’s in the index?</summary><p>{stats.codeforces.toLocaleString()} Codeforces problems and {stats.leetcode.toLocaleString()} LeetCode problems cover {stats.tag_count} tags. The model uses {stats.lsa_dimensions} text dimensions and {stats.fused_dimensions} combined dimensions. Indexed ratings span {stats.rating_min}–{stats.rating_max}.</p></details>}
  </section>;
}
