"""Intelligent 4-stage medicine search pipeline: normalization -> RapidFuzz -> sentence-transformers -> location/stock ranking."""

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional, Sequence, Tuple

import numpy as np
from rapidfuzz import fuzz, process
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.analytics import SearchLog
from app.models.inventory import InventoryItem
from app.models.medicine import Medicine
from app.schemas.search import MedicineSearchCandidate, MedicineSearchResponse
from app.services.availability_service import SAFETY_DISCLAIMER, haversine_km

logger = logging.getLogger(__name__)

_PUNCT_RE = re.compile(r"[^a-z0-9\s]+")
_ALPHA_NUM_BOUNDARY_RE = re.compile(r"([a-z])(\d)|(\d)([a-z])")
_UNIT_SPACE_RE = re.compile(r"\b(\d+)\s+(mg|mcg|ml|gm|g|iu)\b")
_SPACE_RE = re.compile(r"\s+")

_UNIT_TOKENS = {"mg", "mcg", "ml", "gm", "g", "iu", "tablet", "tablets", "capsule", "capsules", "syrup", "sr", "er"}


def normalize_search_query(raw: str) -> str:
    """Normalize medicine query text, splitting glued brand+strength tokens and standardizing spacing."""
    if not raw:
        return ""
    s = raw.lower().strip()
    s = _PUNCT_RE.sub(" ", s)
    s = _ALPHA_NUM_BOUNDARY_RE.sub(lambda m: f"{m.group(1) or m.group(3)} {m.group(2) or m.group(4)}", s)
    s = _UNIT_SPACE_RE.sub(r"\1\2", s)
    return _SPACE_RE.sub(" ", s).strip()


@dataclass
class _MedRecord:
    id: int
    source_product_id: Optional[int]
    brand_name: str
    generic_name: Optional[str]
    strength: Optional[str]
    dosage_form: Optional[str]
    pack_size: Optional[float]
    pack_unit: Optional[str]
    category: Optional[str]
    manufacturer: str
    mrp_inr: Optional[float]
    composition: Optional[str]
    is_discontinued: bool
    in_inventory_universe: bool
    norm_brand: str
    norm_generic: str
    norm_full: str
    compact_brand: str
    semantic_text: str


class _SemanticScorer:
    """Lazy-loaded sentence-transformers encoder with embedding cache and TF-IDF fallback."""

    def __init__(self) -> None:
        self._model = None
        self._attempted = False
        self._vec_cache: Dict[str, np.ndarray] = {}

    def _get_model(self):
        settings = get_settings()
        if not settings.ENABLE_SEMANTIC_MODEL:
            return None
        if not self._attempted:
            self._attempted = True
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
            except Exception as exc:
                logger.warning("Falling back to TF-IDF semantic scorer (SentenceTransformer unavailable): %s", exc)
                self._model = None
        return self._model

    def score(self, query: str, candidate_texts: Sequence[str]) -> List[float]:
        if not candidate_texts:
            return []
        model = self._get_model()
        if model is not None:
            try:
                q_vec = model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
                missing = [t for t in candidate_texts if t not in self._vec_cache]
                if missing:
                    unique_missing = list(dict.fromkeys(missing))
                    vecs = model.encode(unique_missing, normalize_embeddings=True, batch_size=64, show_progress_bar=False)
                    if len(self._vec_cache) > 25000:
                        self._vec_cache.clear()
                    for txt, vec in zip(unique_missing, vecs):
                        self._vec_cache[txt] = vec
                c_mat = np.stack([self._vec_cache[t] for t in candidate_texts])
                sims = (c_mat @ q_vec).tolist()
                return [float(max(0.0, min(1.0, (s + 1.0) / 2.0 if s < 0 else s))) for s in sims]
            except Exception as exc:
                logger.warning("SentenceTransformer inference failed, using TF-IDF fallback: %s", exc)

        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        mat = vec.fit_transform([query, *candidate_texts])
        sims = cosine_similarity(mat[0:1], mat[1:])[0]
        return [float(max(0.0, min(1.0, s))) for s in sims]


_SEMANTIC_SCORER = _SemanticScorer()


class _CatalogueIndex:
    """In-memory hybrid search index built from active medicines in the database."""

    def __init__(self, records: List[_MedRecord]) -> None:
        self.records = records
        self.token_to_indices: Dict[str, List[int]] = {}
        self.universe_indices: List[int] = []
        self.vocab_terms: List[str] = []
        self.vocab_set: set[str] = set()
        self.term_to_indices: Dict[str, List[int]] = {}

        vocab_freq: Dict[str, int] = {}
        for idx, rec in enumerate(records):
            if rec.in_inventory_universe:
                self.universe_indices.append(idx)

            tokens = set(rec.norm_full.split())
            for tok in tokens:
                if len(tok) >= 2:
                    self.token_to_indices.setdefault(tok, []).append(idx)
                    if tok.isalpha() and len(tok) >= 4 and tok not in _UNIT_TOKENS:
                        vocab_freq[tok] = vocab_freq.get(tok, 0) + (10 if rec.in_inventory_universe else 1)
                        self.term_to_indices.setdefault(tok, []).append(idx)

            if rec.norm_generic:
                vocab_freq[rec.norm_generic] = vocab_freq.get(rec.norm_generic, 0) + 10

        # Keep generics, stocked-universe words, and common brand tokens for sub-10ms RapidFuzz matching
        self.vocab_terms = [
            t for t, freq in sorted(vocab_freq.items(), key=lambda kv: kv[1], reverse=True) if freq >= 2 or len(vocab_freq) < 5000
        ][:12000]
        self.vocab_set = set(vocab_freq.keys())


_INDEX_CACHE: Dict[Tuple[str, int], _CatalogueIndex] = {}


def clear_search_index_cache() -> None:
    """Reset in-memory search index cache (used by tests or after catalogue re-ingest)."""
    _INDEX_CACHE.clear()


def _get_or_build_index(db: Session) -> _CatalogueIndex:
    bind_url = str(db.get_bind().url)
    rows = db.execute(
        select(
            Medicine.id,
            Medicine.source_product_id,
            Medicine.brand_name,
            Medicine.generic_name,
            Medicine.strength,
            Medicine.dosage_form,
            Medicine.pack_size,
            Medicine.pack_unit,
            Medicine.category,
            Medicine.manufacturer,
            Medicine.mrp_inr,
            Medicine.composition,
            Medicine.is_discontinued,
            Medicine.in_inventory_universe,
        ).where(Medicine.is_discontinued.is_(False))
        .order_by(Medicine.in_inventory_universe.desc(), Medicine.id.asc())
    ).all()

    cache_key = (bind_url, len(rows))
    if cache_key in _INDEX_CACHE:
        return _INDEX_CACHE[cache_key]

    records: List[_MedRecord] = []
    for r in rows:
        nb = normalize_search_query(r.brand_name)
        ng = normalize_search_query(r.generic_name or "")
        st = normalize_search_query(r.strength or "")
        df = normalize_search_query(r.dosage_form or "")
        nf = _SPACE_RE.sub(" ", f"{nb} {ng} {st} {df}").strip()
        cb = nb.replace(" ", "")
        sem_txt = " ".join(p for p in [r.brand_name, r.generic_name or "", r.strength or "", r.dosage_form or "", r.category or ""] if p)
        records.append(
            _MedRecord(
                id=r.id,
                source_product_id=r.source_product_id,
                brand_name=r.brand_name,
                generic_name=r.generic_name,
                strength=r.strength,
                dosage_form=r.dosage_form,
                pack_size=r.pack_size,
                pack_unit=r.pack_unit,
                category=r.category,
                manufacturer=r.manufacturer,
                mrp_inr=r.mrp_inr,
                composition=r.composition,
                is_discontinued=r.is_discontinued,
                in_inventory_universe=r.in_inventory_universe,
                norm_brand=nb,
                norm_generic=ng,
                norm_full=nf,
                compact_brand=cb,
                semantic_text=sem_txt,
            )
        )

    index = _CatalogueIndex(records)
    _INDEX_CACHE.clear()
    _INDEX_CACHE[cache_key] = index
    return index


class SearchService:
    """Executes intelligent typo-tolerant + semantic search and joins live pharmacy stock."""

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _detect_typo_correction(norm_query: str, index: _CatalogueIndex) -> Tuple[Optional[str], List[str]]:
        tokens = norm_query.split()
        if not tokens or not index.vocab_terms:
            return None, []

        corrected_tokens: List[str] = []
        changed = False
        suggestions: List[str] = []

        for tok in tokens:
            if tok.isdigit() or len(tok) < 4 or tok in _UNIT_TOKENS or tok in index.vocab_set:
                corrected_tokens.append(tok)
                continue

            matches = process.extract(
                tok,
                index.vocab_terms,
                scorer=fuzz.WRatio,
                limit=3,
                score_cutoff=74,
            )
            if matches:
                best_term, _score, _ = matches[0]
                corrected_tokens.append(best_term)
                if best_term != tok:
                    changed = True
                for cand_term, _, _ in matches:
                    if cand_term not in suggestions:
                        suggestions.append(cand_term)
            else:
                corrected_tokens.append(tok)

        did_you_mean = " ".join(corrected_tokens) if changed else None
        return did_you_mean, suggestions[:5]

    @staticmethod
    def _shortlist_indices(query_variants: List[str], index: _CatalogueIndex, max_pool: int = 250) -> List[int]:
        pool_scores: Dict[int, int] = {}

        # Always consider stocked universe entries first
        for idx in index.universe_indices:
            pool_scores[idx] = pool_scores.get(idx, 0) + 1

        for qv in query_variants:
            for tok in qv.split():
                if tok in index.token_to_indices:
                    hits = index.token_to_indices[tok]
                    for idx in hits[:400]:
                        pool_scores[idx] = pool_scores.get(idx, 0) + 3
                elif len(tok) >= 4:
                    # Fuzzy-expand rare/typo token into matching vocab terms
                    fuzzy_terms = process.extract(tok, index.vocab_terms, scorer=fuzz.WRatio, limit=4, score_cutoff=72)
                    for term, _, _ in fuzzy_terms:
                        for idx in index.term_to_indices.get(term, [])[:120]:
                            pool_scores[idx] = pool_scores.get(idx, 0) + 2

        ranked = sorted(
            pool_scores.items(),
            key=lambda kv: (kv[1], int(index.records[kv[0]].in_inventory_universe)),
            reverse=True,
        )
        return [idx for idx, _ in ranked[:max_pool]]

    def search_medicines(
        self,
        q: str,
        city: Optional[str] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
        radius_km: Optional[float] = None,
        sort_by: Literal["relevance", "distance", "price"] = "relevance",
        limit: int = 20,
        user_id: Optional[int] = None,
        log_search: bool = True,
    ) -> MedicineSearchResponse:
        norm_query = normalize_search_query(q)
        if not norm_query:
            return MedicineSearchResponse(
                query=q,
                normalized_query="",
                did_you_mean=None,
                suggestions=[],
                results=[],
                total_candidates=0,
                safety_notice=SAFETY_DISCLAIMER,
            )

        index = _get_or_build_index(self.db)
        if not index.records:
            return MedicineSearchResponse(
                query=q,
                normalized_query=norm_query,
                did_you_mean=None,
                suggestions=[],
                results=[],
                total_candidates=0,
                safety_notice=SAFETY_DISCLAIMER,
            )

        did_you_mean, suggestions = self._detect_typo_correction(norm_query, index)
        query_variants = [norm_query]
        if did_you_mean and did_you_mean != norm_query:
            query_variants.append(did_you_mean)

        effective_query = did_you_mean or norm_query
        compact_query = effective_query.replace(" ", "")

        shortlist_idxs = self._shortlist_indices(query_variants, index)

        # Stage 2: RapidFuzz scoring across shortlist
        scored_fuzzy: List[Tuple[int, float, float, Literal["exact", "fuzzy", "semantic"]]] = []
        for idx in shortlist_idxs:
            rec = index.records[idx]
            if (
                rec.norm_brand == norm_query
                or rec.norm_generic == norm_query
                or rec.compact_brand == compact_query
                or rec.norm_brand == effective_query
                or rec.norm_generic == effective_query
            ):
                exact_boost = 1.0
                f_score = 100.0
                stage: Literal["exact", "fuzzy", "semantic"] = "exact"
            elif (
                rec.norm_brand.startswith(effective_query)
                or rec.norm_generic.startswith(effective_query)
                or effective_query in rec.norm_full
                or compact_query in rec.compact_brand
            ):
                exact_boost = 0.85
                f_score = float(
                    max(
                        fuzz.WRatio(effective_query, rec.norm_brand),
                        fuzz.WRatio(effective_query, rec.norm_full),
                        fuzz.WRatio(effective_query, rec.norm_generic) if rec.norm_generic else 0.0,
                    )
                )
                stage = "exact"
            else:
                exact_boost = 0.0
                f_score = float(
                    max(
                        fuzz.WRatio(effective_query, rec.norm_brand),
                        fuzz.token_set_ratio(effective_query, rec.norm_full),
                        fuzz.WRatio(effective_query, rec.norm_generic) if rec.norm_generic else 0.0,
                    )
                )
                stage = "fuzzy" if f_score >= 65.0 else "semantic"

            scored_fuzzy.append((idx, exact_boost, f_score, stage))

        scored_fuzzy.sort(
            key=lambda t: (t[1], t[2], int(index.records[t[0]].in_inventory_universe)),
            reverse=True,
        )
        top_for_semantic = scored_fuzzy[: min(15, len(scored_fuzzy))]

        # Stage 3: Semantic reranking
        sem_texts = [index.records[t[0]].semantic_text for t in top_for_semantic]
        sem_scores = _SEMANTIC_SCORER.score(effective_query, sem_texts)

        # Stage 4: Combined confidence + live availability join
        candidate_med_ids = [index.records[t[0]].id for t in top_for_semantic]
        inv_rows = (
            self.db.execute(
                select(InventoryItem)
                .options(joinedload(InventoryItem.pharmacy))
                .where(InventoryItem.medicine_id.in_(candidate_med_ids), InventoryItem.quantity > 0)
            )
            .unique()
            .scalars()
            .all()
        )

        has_coords = lat is not None and lng is not None
        stock_by_med: Dict[int, List[Tuple[float, Optional[float]]]] = {}
        for item in inv_rows:
            pharm = item.pharmacy
            if city and pharm.city.strip().lower() != city.strip().lower():
                continue
            dist = haversine_km(lat, lng, pharm.latitude, pharm.longitude) if has_coords else None
            if radius_km is not None and dist is not None and dist > radius_km:
                continue
            stock_by_med.setdefault(item.medicine_id, []).append((item.selling_price_inr, dist))

        candidates: List[MedicineSearchCandidate] = []
        for (idx, exact_boost, f_score, stage), sem_score in zip(top_for_semantic, sem_scores):
            rec = index.records[idx]
            conf = round(min(1.0, 0.35 * exact_boost + 0.40 * (f_score / 100.0) + 0.25 * sem_score), 4)
            if conf < 0.25 and exact_boost == 0.0:
                continue

            listings = stock_by_med.get(rec.id, [])
            if radius_km is not None and has_coords and not listings:
                continue

            avail_count = len(listings)
            min_price = min((p for p, _ in listings), default=None)
            dists = [d for _, d in listings if d is not None]
            nearest_dist = min(dists) if dists else None

            candidates.append(
                MedicineSearchCandidate(
                    id=rec.id,
                    source_product_id=rec.source_product_id,
                    brand_name=rec.brand_name,
                    generic_name=rec.generic_name,
                    strength=rec.strength,
                    dosage_form=rec.dosage_form,
                    pack_size=rec.pack_size,
                    pack_unit=rec.pack_unit,
                    category=rec.category,
                    manufacturer=rec.manufacturer,
                    mrp_inr=rec.mrp_inr,
                    composition=rec.composition,
                    is_discontinued=rec.is_discontinued,
                    confidence_score=conf,
                    fuzzy_score=round(f_score, 2),
                    semantic_score=round(sem_score, 4),
                    match_stage=stage,
                    available_pharmacies_count=avail_count,
                    min_price_inr=min_price,
                    nearest_distance_km=nearest_dist,
                )
            )

        if sort_by == "distance":
            candidates.sort(
                key=lambda c: (
                    c.nearest_distance_km is None,
                    c.nearest_distance_km if c.nearest_distance_km is not None else 9999.0,
                    -c.confidence_score,
                )
            )
        elif sort_by == "price":
            candidates.sort(
                key=lambda c: (
                    c.min_price_inr is None,
                    c.min_price_inr if c.min_price_inr is not None else 999999.0,
                    -c.confidence_score,
                )
            )
        else:
            candidates.sort(
                key=lambda c: (
                    c.confidence_score + (0.08 if c.available_pharmacies_count > 0 else 0.0),
                    c.available_pharmacies_count,
                ),
                reverse=True,
            )

        top_results = candidates[:limit]

        if log_search:
            try:
                top_hit = top_results[0] if top_results else None
                self.db.add(
                    SearchLog(
                        user_id=user_id,
                        query_text=q[:250],
                        matched_query=(did_you_mean or norm_query)[:250],
                        matched_medicine_id=top_hit.id if top_hit else None,
                        city=city,
                        latitude=lat,
                        longitude=lng,
                        results_count=sum(c.available_pharmacies_count for c in top_results),
                        result_status="available"
                        if any(c.available_pharmacies_count > 0 for c in top_results)
                        else "unavailable",
                        searched_at=datetime.now(timezone.utc),
                    )
                )
                self.db.commit()
            except Exception:
                self.db.rollback()

        return MedicineSearchResponse(
            query=q,
            normalized_query=norm_query,
            did_you_mean=did_you_mean,
            suggestions=suggestions,
            results=top_results,
            total_candidates=len(candidates),
            safety_notice=SAFETY_DISCLAIMER,
        )
