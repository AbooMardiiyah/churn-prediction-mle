# Smaller inference runtime

Render and the local native Compose override use the same `Dockerfile.api`.
The default `make start` still selects the standard Python API.

| Image | Standard Docker disk usage | Native runtime | Result |
|---|---:|---:|---|
| API | 491 MB | 217 MB | Native XGBoost is about 56% smaller |

Measured on Linux x86-64 with Python 3.12. Docker disk usage includes stored image
layers. Streamlit remains a separate UI; deploy it on Community Cloud as described
in the [deployment guide](DEPLOYMENT_OPTIONS.md).

## Native API

- Keep the trained XGBoost model JSON and the existing API routes.
- Export fitted encoder categories to JSON before deployment.
- Include only the four serving JSON files in `deploy/model/` for the API build.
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
Refresh the deployed JSON bundle after replacing the trained artifacts:

```bash
uv run python scripts/export_native_bundle.py models/week5_serving deploy/model
```

Validation: 28 tests passed. All 5,986 training/evaluation records matched the
original feature values, probabilities, and contributions within test tolerances.
Live checks passed for single predictions, 205-customer batch chunking, invalid
requests, CSV/Excel intake and scoring, the single-customer UI, and 16 concurrent
requests. The exported deployment bundle and Streamlit Cloud API configuration
were also checked. Training dependencies stay in the development environment.

## uv

Copy a pinned uv binary into builder stages to install the runtime lockfiles quickly.
Copy only the installed environment into the final image. Do not sync this project's
full training dependency set into a serving image. uv is absent from the final
native API image; changing to a uv-branded Python base alone does not remove
scientific libraries.

References: [XGBoost C API](https://xgboost.readthedocs.io/en/release_3.2.0/c.html),
[uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/).
