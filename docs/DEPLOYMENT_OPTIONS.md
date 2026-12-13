# Deploy Streamlit and FastAPI from one repository

There is one backend and one frontend:

- Locally: the backend runs in Docker; Streamlit runs directly on your computer.
- Deployed: Render runs the backend; Streamlit Community Cloud runs the frontend.
- Both cloud services connect to the same GitHub repository and deployment branch.

```text
Browser -> Streamlit -> HTTPS -> FastAPI -> saved XGBoost model
```

## Local commands

```bash
make start   # Build/start the backend and remove any old frontend Docker container
make ui      # After make start finishes: run Streamlit in this terminal
```

Open http://localhost:8501. The UI calls http://localhost:8000.
Stop the frontend with Ctrl+C in its terminal. `make stop` stops the backend.
`make ui` installs only the UI requirements into `.venv-ui/`, using Python 3.12.
The training `.venv/` is separate. No frontend Dockerfile or container is needed.
See [Getting started](GETTING_STARTED.md) for installing tools, Windows/WSL setup,
and the separate notebook/training workflow. The included serving model works
without downloading training data or running notebooks.

## Files to keep

| File | Purpose |
|---|---|
| `Dockerfile` and `.dockerignore` | The only backend image; excludes UI, data and training tools |
| `compose.yaml` | Runs only the backend for local use |
| `render.yaml` | Configures that same backend on Render |
| `requirements-api.in` / `.txt` | API dependency inputs and generated pinned requirements |
| `src/ui/requirements.in` / `.txt` | UI dependency inputs and generated pinned requirements |
| `src/inference_pipeline/predict.py` | The single serving implementation |
| `deploy/model/*.json` | Model, fitted categories, feature order and metadata |
| `pyproject.toml` / `uv.lock` | Training and development environment |

Keep notebooks, reports, training/feature code and tests in the repository.
They are not copied into the backend image. Never commit `.venv/`, `.venv-ui/`,
datasets, caches, `.env` files or `.streamlit/secrets.toml`.

## 1. Deploy the backend on Render

1. Push the deployment files to GitHub. This project's repository is
   `AbooMardiiyah/churn-prediction-mle`; students should use their own copy.
2. Sign in at [Render](https://dashboard.render.com/) with GitHub.
3. Select **New > Blueprint**, then the repository and deployment branch.
4. Review the `churn-api` service from `render.yaml`, choose the Free plan, and deploy.
5. Copy the service's actual HTTPS URL. Open `/health` and confirm `status: ready`.
   Open `/docs` and try `/predict` with `examples/customer.json`.

For a manually configured Web Service:

| Setting | Value |
|---|---|
| Runtime / Language | Docker |
| Root directory | Leave blank |
| Dockerfile path | `./Dockerfile` |
| Build context | `.` |
| Command override | Leave blank |
| Environment variable | `PORT=8000` |
| Health check path | `/health` |

If you previously configured `Dockerfile.api`, change that setting to `Dockerfile`
(or sync the updated Blueprint) before the next deployment.

## 2. Deploy the frontend on Streamlit Community Cloud

1. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub.
2. Create an app from the **same repository and branch** as the backend.
3. Main file path: `src/ui/app.py`.
4. Before clicking Deploy, open **Advanced settings**, explicitly select
   **Python 3.12**, and set **Secrets**. Do not rely on the platform's default:

```toml
CHURN_API_URL = "https://your-actual-backend.onrender.com"
```

5. Deploy. Build logs should select `src/ui/requirements.txt`, which contains only
   UI dependencies, rather than the root training `uv.lock`.
6. Open the Streamlit URL. Test sample scoring, a single customer, CSV/Excel upload,
   validation, scoring and downloads.

Use the Streamlit URL to share the app with students. The Render URL is the API
address; it serves `/health`, `/docs`, `/predict` and `/batch`.

The frontend calls the public HTTPS API URL. `localhost` is only for local use;
Docker service names are not public URLs. The existing local environment variable
`CHURN_API_URL` takes precedence over Streamlit Secrets. Single and batch scoring
use the same configuration. Requests are server-to-server, so browser CORS changes
are not required for this setup.

## Recover from a failed Streamlit deployment

If Cloud reports `ModuleNotFoundError: No module named 'src'`, use the latest
`main` branch. The entrypoint explicitly adds the repository root to Python's
import path before loading shared modules. Keep `src/ui/app.py` as the main file;
installing the root training project is unnecessary. Reboot the app if it has
not picked up the new commit.

If the logs also show Python 3.14, redeploy on the tested Python 3.12 setup:

1. Save the existing app URL and Secrets from its settings.
2. Delete only the failed Streamlit app from its workspace menu. Keep the GitHub
   repository and Render service.
3. Create the app again using the same repository, branch `main`, and entrypoint
   `src/ui/app.py`. Reuse the saved subdomain if desired.
4. Before deploying, open Advanced settings, choose Python 3.12, restore
   `CHURN_API_URL` with the public Render base URL, and save.
5. Deploy. Confirm `/health` on Render returns `status: ready`, then load sample
   customers in Streamlit and assess their risk.

Streamlit currently requires deleting and redeploying an app to change its Python
version; rebooting preserves the existing version. See
[Python version changes](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/upgrade-python)
and [rebooting an app](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/reboot-your-app).

## Updating the model and dependencies

The four serving JSON files total about 380 KB. After replacing the fitted model
and encoder, refresh them together and run the inference parity tests:

```bash
uv run python scripts/export_bundle.py models/week5_serving deploy/model
uv run pytest tests/test_inference.py
```

Edit runtime dependency inputs in the two `.in` files, then run `make lock`.
Commit both inputs and generated `.txt` files. Keep training dependencies in
`pyproject.toml` and `uv.lock`. The backend's XGBoost CPU wheel is pinned separately
in its Docker builder; changing it requires updating its version and hashes there.

## Hosting expectations

Free Render services sleep after 15 idle minutes and can take about a minute to
wake. Portfolio readiness checks allow 120 seconds. Retry a first single-customer
request if it times out during startup; open `/health` before a class demonstration.
Check actual RAM usage while scoring: image storage is a different measurement.
GitHub updates can rebuild both deployments. If the backend URL changes, update
Streamlit Secrets and restart that app.

References checked 2026-12-13:
[Streamlit dependency selection](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies),
[Streamlit secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management),
[Render Blueprints](https://render.com/docs/blueprint-spec),
[Render Docker](https://render.com/docs/docker),
[Render free services](https://render.com/docs/free).
