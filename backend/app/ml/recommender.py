"""Rank related editions and cross-platform practice from the fused embeddings."""
from __future__ import annotations

import json
import os
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from ..config import settings
from ..models import Problem, difficulty_label
from .lsa import LSAEncoder
from .preprocessing import build_corpus, graph_tags, normalize_tags
from .series import edition
from .spectral import SpectralEmbedder


@dataclass
class Recommendation:
    id: str
    platform: str
    title: str
    url: str
    tags: list[str]
    difficulty: str
    rating_unified: float | None
    similarity: float
    reason: str


class Recommender:
    """Trains the full pipeline and serves bridge recommendations."""

    def __init__(self):
        self.problems: list[Problem] = []
        self.lsa = LSAEncoder()
        self.spectral = SpectralEmbedder()
        self.matrix: np.ndarray | None = None      # fused, L2-normalized (N, D)
        self.id_to_idx: dict[str, int] = {}
        self._fitted = False

    # ----------------------------------------------------------------- fit
    def fit(self, problems: list[Problem]) -> "Recommender":
        problems = [p for p in problems if p.rating_unified is not None and p.tags]
        if len(problems) < 4:
            raise ValueError("Need at least 4 rated, tagged problems to train.")

        self.problems = problems
        self._index_catalog()

        # --- Phase 2: LSA over tag-boosted corpus ---
        corpus = [build_corpus(p.text, p.tags) for p in problems]
        semantic = self.lsa.fit(corpus)

        # --- Phase 3: spectral embedding ---
        g_tags = [graph_tags(p.tags) for p in problems]
        ratings = [p.rating_unified for p in problems]
        structural = self.spectral.fit(g_tags, ratings, semantic)

        # --- Phase 4: fusion ---
        fused = np.hstack([semantic, structural]).astype(np.float64)
        fused = normalize(fused)  # global L2 normalization
        self.matrix = fused
        self._fitted = True
        return self

    def _index_catalog(self):
        self.id_to_idx = {p.id: i for i, p in enumerate(self.problems)}
        self.ratings = np.array([p.rating_unified for p in self.problems])
        self.platforms = np.array([p.platform for p in self.problems])
        self.platform_names = np.unique(self.platforms)
        self.tag_encoder = TfidfVectorizer(analyzer=normalize_tags)
        self.tag_matrix = self.tag_encoder.fit_transform([p.tags for p in self.problems])
        self.families = defaultdict(list)
        for i, problem in enumerate(self.problems):
            marker = edition(problem)
            if marker:
                key, part = marker
                self.families[key].append((i, part))

    # -------------------------------------------------------------- query
    def recommend(self, target: Problem, top_k: int | None = None) -> list[Recommendation]:
        if not self._fitted or self.matrix is None:
            raise RuntimeError("Recommender is not fitted.")

        idx = self.id_to_idx.get(target.id)
        if idx is not None:
            target_vec = self.matrix[idx]            # exact precomputed fused vector
        else:
            target_vec = self._vectorize_single(target)  # unseen problem
        target_tags = self.tag_matrix[idx] if idx is not None else self.tag_encoder.transform([target.tags])
        sims = self.matrix @ target_vec
        if target_tags.nnz:
            tag_scores = (self.tag_matrix @ target_tags.T).toarray().ravel()
            sims = 0.75 * sims + 0.25 * tag_scores
        return self._select_bridges(sims, target, top_k or settings.bridge_top_k, idx)

    # ---------------------------------------------------- internal helpers
    def _vectorize_single(self, target: Problem) -> np.ndarray:
        """Build the fused vector for an arbitrary (possibly unseen) problem.

        The LSA half comes from the fitted encoder. A single new node has a
        trivial spectrum, so its structural half is zero-padded to match the
        fused dimensionality; the dominant tag-boosted semantic signal still
        drives the recommendation. (DB problems always use their exact
        precomputed vector instead.)
        """
        corpus = build_corpus(target.text, target.tags)
        semantic = self.lsa.transform([corpus])[0]
        structural_dim = self.matrix.shape[1] - self.lsa.dim
        structural = np.zeros(structural_dim, dtype=np.float64)
        fused = np.concatenate([semantic, structural])
        norm = np.linalg.norm(fused)
        if norm:
            fused = fused / norm
        return fused

    def _select_bridges(self, sims, target, top_k, skip_idx) -> list[Recommendation]:
        # Ease affects ranking, while similarity continues to describe the topical match.
        # Prefer the bridge window, with a steeper penalty for going above the target.
        gap = target.rating_unified - self.ratings if target.rating_unified is not None else np.zeros_like(self.ratings)
        lower, upper = settings.bridge_lower, settings.bridge_upper
        penalty = np.maximum(lower - gap, 0) / 1000 + np.maximum(gap - upper, 0) / 1800
        outside = (gap < -150) | (gap > 600)
        order = np.lexsort((-sims, penalty - sims, outside))

        family = []
        marker = edition(target)
        if marker:
            key, part = marker
            # Prefer the closest earlier edition, then the closest later one.
            siblings = [(i, n) for i, n in self.families.get(key, ()) if n != part and i != skip_idx]
            siblings.sort(key=lambda item: (item[1] > part, abs(item[1] - part), -sims[item[0]]))
            family = [i for i, _ in siblings]

        # Reserve one slot per available platform when k permits. Membership is
        # chosen from the global ordering so top_k=1 also gets the best candidate.
        if skip_idx is not None:
            order = order[order != skip_idx]
        if family:
            order = np.concatenate((family, order[~np.isin(order, family)]))
        positions = set()
        if top_k >= len(self.platform_names):
            ranked_platforms = self.platforms[order]
            for platform in self.platform_names:
                matches = np.flatnonzero(ranked_platforms == platform)
                if len(matches):
                    positions.add(matches[0])
        for pos in range(min(top_k, len(order))):
            if len(positions) == top_k:
                break
            positions.add(pos)

        results = []
        for i in order[sorted(positions)]:
            p = self.problems[i]
            if i in family:
                reason = "same-series"
            elif target.rating_unified is not None and lower <= gap[i] <= upper:
                reason = "bridge"
            else:
                reason = "nearest" if outside[i] else "bridge-relaxed"
            results.append(Recommendation(
                id=p.id, platform=p.platform, title=p.title, url=p.url,
                tags=normalize_tags(p.tags), difficulty=difficulty_label(p.rating_unified),
                rating_unified=p.rating_unified, similarity=round(float(sims[i]), 4),
                reason=reason,
            ))
        return results

    # ------------------------------------------------------------ search
    def search(self, query: str, limit: int = 10) -> list[Problem]:
        q = query.strip().lower()
        if not q:
            return []
        scored: list[tuple[float, Problem]] = []
        for p in self.problems:
            hay = (p.title + " " + p.id).lower()
            score = 4.0 if q in (p.title.lower(), p.id.lower()) else _fuzzy_score(q, hay)
            if score > 0:
                scored.append((score, p))
        scored.sort(key=lambda x: -x[0])
        return [p for _, p in scored[:limit]]

    # ----------------------------------------------------------- persist
    def save(self, artifacts_dir=None):
        d = settings.artifacts_dir if artifacts_dir is None else artifacts_dir
        d = os.fspath(d)
        self.lsa.save(os.path.join(d, "lsa.joblib"))
        np.save(os.path.join(d, "fused_matrix.npy"), self.matrix)
        meta = [{
            "id": p.id, "platform": p.platform, "title": p.title, "url": p.url,
            "tags": p.tags, "difficulty": p.difficulty,
            "rating_raw": p.rating_raw, "rating_unified": p.rating_unified,
            "text": p.text, "contest_id": p.contest_id, "index": p.index,
            "frontend_id": p.frontend_id,
        } for p in self.problems]
        with open(os.path.join(d, "problems.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)
        with open(os.path.join(d, "version.txt"), "w", encoding="utf-8") as f:
            f.write("1")

    @classmethod
    def load(cls, artifacts_dir=None) -> "Recommender":
        d = settings.artifacts_dir if artifacts_dir is None else artifacts_dir
        d = os.fspath(d)
        rec = cls()
        rec.lsa = LSAEncoder.load(os.path.join(d, "lsa.joblib"))
        rec.matrix = np.load(os.path.join(d, "fused_matrix.npy"))
        with open(os.path.join(d, "problems.json"), encoding="utf-8") as f:
            meta = json.load(f)
        rec.problems = [Problem(**m) for m in meta]
        rec._index_catalog()
        rec._fitted = True
        return rec


def _fuzzy_score(query: str, hay: str) -> float:
    """Tiny relevance score: exact token matches boost the rank."""
    if query in hay:
        return 3.0
    score = 0.0
    for tok in query.split():
        if tok in hay:
            score += 1.0
    return score / len(query.split())
