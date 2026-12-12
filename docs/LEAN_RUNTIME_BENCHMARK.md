# Smaller inference images: benchmark

The default app and running services remain unchanged. Alternatives are opt-in.

| Image | Current Docker disk usage | Alternative | Result |
|---|---:|---:|---|
| API | 491 MB | 217 MB | Native XGBoost is about 56% smaller |
| Streamlit | 653 MB | 1.04 GB | Conda Arrow core is larger; do not adopt it |

Measured on Linux x86-64 with Python 3.12. Docker disk usage includes stored image
layers. Image-content sizes: API 115.3 → 52.3 MB; UI 153.5 → 243.0 MB.

## Native API

- Keep the trained XGBoost model JSON and the existing API routes.
- Export fitted encoder categories to JSON at build time.
- Use the official XGBoost C API for probabilities and exact feature contributions.
- Use standard Python for the same 29 features.
- Copy the CPU library and its bundled OpenMP dependency into the final image.
- Exclude NumPy, Pandas, SciPy, scikit-learn, Joblib, and Python XGBoost from runtime.
- Run parity checks on training/evaluation records; leave the holdout untouched.

```bash
make build-native       # Build only; does not change running apps
make start-native       # Explicitly switch API; keep the working Streamlit UI
make stop               # Stop both services
make start              # Return to the standard Python API
```

Rebuild with `make build-native` after changing native code. `make start-native`
starts the already-built image. Keep trained artifacts in `models/week5_serving/`.

Validation: 26 tests passed. All 5,986 training/evaluation records matched the
original feature values, probabilities, and contributions within test tolerances.
Live checks passed for single predictions, 205-customer batch chunking, invalid
requests, CSV/Excel intake and scoring, the single-customer UI, and 16 concurrent
requests. Both experimental services passed their health checks. The temporary
benchmark containers were removed; the main services were not restarted.

## Minimal Arrow experiment

`Dockerfile.experiments` also builds `frontend-core`. It uses Conda's
`pyarrow-core`, keeps Streamlit/CSV/Excel functionality, and records Conda's explicit
package list inside the image. Conda's C++ dependencies and Python environment
outweigh the reduced Arrow package. It is a benchmark, not a deployment recommendation.
Resolve and freeze that Conda environment before any future production adoption.

```bash
make build-experiments
docker compose -p churn-bench -f compose.experiments.yaml up -d --wait
docker compose -p churn-bench -f compose.experiments.yaml down
```

These benchmark services publish no host ports and use a separate project/network.

## uv

Copy a pinned uv binary into builder stages to install the runtime lockfiles quickly.
Copy only the installed environment into the final image. Do not sync this project's
full training dependency set into a serving image. uv is absent from both final
experimental images; changing to a uv-branded Python base alone does not remove
scientific libraries.

References: [XGBoost C API](https://xgboost.readthedocs.io/en/release_3.2.0/c.html),
[Arrow package variants](https://arrow.apache.org/docs/python/install.html#differences-between-conda-forge-packages),
[uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/).
