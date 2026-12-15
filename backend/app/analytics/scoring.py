"""Pure, relative multi-criteria scoring (no API or database dependencies)."""
from dataclasses import dataclass
from collections.abc import Mapping, Sequence
import math

CRITERIA = ('accessible_population', 'mean_travel_time', 'competitor_count')
BENEFIT_CRITERIA = {'accessible_population'}


class ScoringDataError(ValueError):
    """Required analytical metrics are missing or inconsistent."""


@dataclass(frozen=True)
class CandidateMetrics:
    candidate_id: str
    accessible_population: int
    mean_travel_time_s: float | None
    competitor_count: int | None = None


@dataclass(frozen=True)
class RankedCandidate:
    candidate_id: str
    criterion_scores: dict[str, float]
    score: float
    rank: int
    zero_population_penalty: bool


@dataclass(frozen=True)
class RankingResult:
    normalised_weights: dict[str, float]
    results: tuple[RankedCandidate, ...]


def normalise_weights(weights: Mapping[str, float]) -> dict[str, float]:
    if set(weights) - set(CRITERIA):
        raise ValueError('Unknown scoring criterion')
    resolved = {key: weights.get(key, 0.0) for key in CRITERIA}
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0
           for v in resolved.values()):
        raise ValueError('Weights must be finite and non-negative')
    if resolved['accessible_population'] == 0 and resolved['mean_travel_time'] == 0:
        raise ValueError('Population or travel time must have a positive weight')
    # Scale first to avoid overflow when adding very large finite weights.
    maximum = max(resolved.values())
    scaled = {key: value / maximum for key, value in resolved.items()}
    total = math.fsum(scaled.values())
    normalised = {key: value / total for key, value in scaled.items()}
    if any(resolved[key] > 0 and normalised[key] == 0 for key in CRITERIA):
        raise ValueError('Weight magnitudes are too different to normalise reliably')
    return normalised


def _nonnegative_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _minmax(value: float, lower: float, upper: float, benefit: bool) -> float:
    if lower == upper:
        return 50.0
    score = 100.0 * ((value - lower) if benefit else (upper - value)) / (upper - lower)
    return min(100.0, max(0.0, score))


def rank_candidates(
    metrics: Sequence[CandidateMetrics],
    weights: Mapping[str, float],
    cutoff_s: float,
) -> RankingResult:
    if len(metrics) < 2 or len(metrics) > 5:
        raise ValueError('Expected between 2 and 5 candidates')
    if len({m.candidate_id for m in metrics}) != len(metrics):
        raise ValueError('Candidate IDs must be unique')
    if not math.isfinite(cutoff_s) or not 60 <= cutoff_s <= 1800:
        raise ValueError('Invalid travel time threshold')
    normalised = normalise_weights(weights)
    active = [key for key, weight in normalised.items() if weight > 0]
    values: dict[str, list[float]] = {key: [] for key in active}
    penalties = []

    for m in metrics:
        if not _nonnegative_integer(m.accessible_population):
            raise ScoringDataError('Invalid or missing population')
        # A null time is legitimate only when no population is accessible.
        if m.accessible_population == 0:
            if m.mean_travel_time_s is not None:
                raise ScoringDataError('Mean travel time must be null for zero population')
            time_for_scoring = cutoff_s
        else:
            t = m.mean_travel_time_s
            if t is None or not math.isfinite(t) or not 0 <= t <= cutoff_s + 1e-6:
                raise ScoringDataError('Invalid or missing mean travel time')
            time_for_scoring = min(t, cutoff_s)
        if m.competitor_count is not None and not _nonnegative_integer(m.competitor_count):
            raise ScoringDataError('Invalid competitor count')
        if 'competitor_count' in active and m.competitor_count is None:
            raise ScoringDataError('Competition data unavailable')
        penalties.append(m.accessible_population == 0 and 'mean_travel_time' in active)
        raw = {'accessible_population': m.accessible_population,
               'mean_travel_time': time_for_scoring,
               'competitor_count': m.competitor_count}
        for key in active:
            values[key].append(float(raw[key]))

    limits = {key: (min(column), max(column)) for key, column in values.items()}
    scored = []
    for i, m in enumerate(metrics):
        criterion_scores = {
            key: _minmax(values[key][i], *limits[key], key in BENEFIT_CRITERIA)
            for key in active
        }
        score = round(math.fsum(criterion_scores[key] * normalised[key] for key in active), 6)
        scored.append((m.candidate_id, criterion_scores, score, penalties[i]))

    # Competition ranking (1, 1, 3); ID only stabilises display order.
    scored.sort(key=lambda row: (-row[2], row[0]))
    ranked = []
    previous_score = None
    rank = 0
    for position, (candidate_id, scores, score, penalty) in enumerate(scored, 1):
        if score != previous_score:
            rank = position
        ranked.append(RankedCandidate(candidate_id, scores, score, rank, penalty))
        previous_score = score
    return RankingResult(normalised, tuple(ranked))
