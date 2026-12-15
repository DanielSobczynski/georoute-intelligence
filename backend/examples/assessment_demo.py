"""Run the application service without HTTP against the configured snapshot."""
from pathlib import Path
from time import perf_counter

from backend.app.core.config import load_settings
from backend.app.core.runtime import build_runtime
from backend.app.schemas.assessment import AssessmentRequest
from backend.app.services.assessment import AssessmentService

ROOT = Path(__file__).resolve().parents[2]


def main():
    runtime = build_runtime(load_settings())
    service = AssessmentService(runtime)
    request = AssessmentRequest.model_validate({
        'candidates': [
            {'id': 'A', 'name': 'Western Krakow', 'coordinates': [19.9100, 50.0600]},
            {'id': 'B', 'name': 'Southern Krakow', 'coordinates': [19.9300, 50.0200]},
            {'id': 'C', 'name': 'Nowa Huta', 'coordinates': [20.0370, 50.0720]},
        ],
        'travel_time_s': 900,
        'direction': 'inbound',
        'profile': 'driving',
        'weights': {'accessible_population': 60, 'mean_travel_time': 40},
    })
    print(f'\nSnapshot: {runtime.snapshot_id}')
    for label, weights in [
        ('Default weights', request.weights),
        ('Equal weights', {'accessible_population': 50, 'mean_travel_time': 50, 'competitor_count': 50}),
    ]:
        payload = request.model_dump()
        if isinstance(weights, dict):
            payload['weights'] = weights
        current_request = AssessmentRequest.model_validate(payload)
        start = perf_counter()
        response = service.assess(current_request)
        # Include serialization in the reported timing.
        json_text = response.model_dump_json(indent=2)
        elapsed = perf_counter() - start
        print(f'\n--- {label} ---')
        print('Normalised weights:', response.normalised_weights.model_dump())
        for result in response.results:
            indicators = result.indicators
            time = ('N/A' if indicators.mean_travel_time_s is None
                    else f'{indicators.mean_travel_time_s / 60:.2f} min')
            print(f'{result.rank}. {result.candidate.name}: {result.score:.6f} | '
                  f'{indicators.accessible_population:,} residents | {time} | '
                  f'{indicators.competitor_count} competitors')
        print(f'Assessment and serialization: {elapsed:.3f} s')
        print('Warnings:', response.metadata.warnings)
        output = ROOT / 'data' / 'processed' / ('assessment_default.json' if label == 'Default weights' else 'assessment_equal.json')
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json_text, encoding='utf-8')
        print(f'Exported: {output}')


if __name__ == '__main__':
    main()
