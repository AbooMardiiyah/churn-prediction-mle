# Instructions: share Docker dependencies

Give these instructions to your AI assistant:

1. Keep FastAPI and Streamlit as two separate services. Keep the API endpoints,
   trained model, preprocessing, and prediction results unchanged.
2. Create `requirements-common.txt` with the backend's tested versions:
   `numpy==2.4.6`, `pandas==3.0.6`, and `pydantic==2.14.2`.
3. Make both service requirements include that file. Pin Streamlit to `1.68.0`
   and openpyxl to `3.1.5`. These support the common versions.
4. Generate separate, fully pinned runtime lockfiles for common, API, and UI
   dependencies. Apply the common versions as constraints when resolving each service.
5. Replace the two Dockerfiles with one multi-stage Dockerfile. Download wheels
   in builder stages. Install common packages once in a shared runtime stage.
   Derive `api` and `frontend` targets from that stage; add only their own packages.
   Keep wheel downloads and build tools outside the final images.
6. Update Compose to build those two targets. Keep `CHURN_API_URL=http://api:8000`,
   the existing ports, health checks, non-root users, and Make commands.
7. Keep datasets, notebooks, `.venv`, Git history, caches, and training-only
   dependencies out of the images. Keep the serving model only in the API image.
8. Build without starting the apps. Run dependency checks and verify identical
   common versions and shared layer IDs. Check inference, explanations, uploads,
   and UI behavior using temporary test containers. Report measured image sizes.

Keep SciPy while the inference libraries require it. Use XGBoost's native TreeSHAP
instead of deploying standalone SHAP/Numba/LLVM; verify equivalent predictions and
explanations. Strip installed package test suites and unused PyDeck notebook assets
in the same Docker layer that installs them. Keep all runtime libraries intact.
Shared layers save storage on the same Docker host; they do not combine process RAM.

After editing dependencies: `make lock`, then `make build`.
Start or restart the apps only when requested: `make start`. Stop them: `make stop`.

References: [Docker reusable stages](https://docs.docker.com/build/building/best-practices/#create-reusable-stages),
[multi-stage builds](https://docs.docker.com/build/building/multi-stage/),
[pip constraints](https://pip.pypa.io/en/stable/user_guide/#constraints-files).
