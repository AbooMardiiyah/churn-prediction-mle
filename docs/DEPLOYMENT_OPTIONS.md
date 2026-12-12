# Deploy one repository to Streamlit Cloud and Render

Keep the existing Streamlit UI and the smaller native FastAPI backend.
Both hosts connect to the same GitHub repository; each uses its own entrypoint
and dependencies. No repository split is required.

```text
Browser -> Streamlit Community Cloud -> HTTPS -> Render FastAPI -> saved model
           src/ui/app.py                        Dockerfile.api
```

## Files prepared in this repository

| File | Purpose |
|---|---|
| `src/ui/requirements.txt` | Cloud installs the UI lockfile instead of the root training dependencies |
| `src/ui/app.py` | Reads the API URL from Streamlit secrets or the local environment |
| `Dockerfile.api` and its `.dockerignore` | Builds only the native API runtime, about 217 MB |
| `deploy/model/*.json` | Model, fitted encoder categories, feature order, and metadata needed for inference |
| `render.yaml` | Configures the Render backend, port 8000, and `/health` check |

The UI does not load a model or run training. Render does not install Streamlit.
Streamlit Cloud copies the repository but installs only the UI dependency file.
The API image excludes notebooks, datasets, and training libraries from runtime.

## 1. Make the prepared files available on GitHub

Review, commit and push the deployment changes to your deployment branch first.
For this project, select `AbooMardiiyah/churn-prediction-mle` on both hosts.
Students should select their own copy of the repository and its deployment branch.

Include `deploy/model/` (four JSON files, about 380 KB), the native inference code,
API Dockerfile and ignore file, runtime locks, export script, UI changes, and
`render.yaml`. Original `models/` files remain ignored. Never commit
`.streamlit/secrets.toml`, `.venv/`, datasets, or caches.

The model JSONs have already been exported. After replacing or retraining the model,
refresh them from the matching model/encoder bundle and rerun parity checks:

```bash
uv run python scripts/export_native_bundle.py models/week5_serving deploy/model
```

## 2. Deploy the backend first: Render

1. Sign in at [Render](https://dashboard.render.com/) using GitHub.
2. Select **New > Blueprint** and connect the repository and deployment branch.
3. Render reads `render.yaml`. Review the `churn-api` service and Free plan, then
   deploy. This uses `Dockerfile.api` with the repository root as build context.
4. Wait for a successful build and healthy service. Copy its actual public URL,
   for example `https://churn-api-xxxx.onrender.com`.
5. Open `<your-api-url>/health`. It should return `status: ready` and a model version.
   Open `<your-api-url>/docs` and try `/predict` with `examples/customer.json`.

If creating a Web Service manually instead of a Blueprint, use these values:

| Setting | Value |
|---|---|
| Runtime / Language | Docker |
| Root directory | Leave blank |
| Dockerfile path | `./Dockerfile.api` |
| Docker build context | `.` |
| Docker command override | Leave blank; use the Dockerfile command |
| Environment variable | `PORT=8000` |
| Health check path | `/health` |

No image registry or separate API repository is needed.

## 3. Deploy the frontend: Streamlit Community Cloud

1. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/) using GitHub.
2. Create an app from the **same repository and branch** used above.
3. Set the main file path to `src/ui/app.py`.
4. In **Advanced settings**, select **Python 3.12** and paste the following into
   **Secrets**, replacing the example URL with the actual Render service URL:

```toml
CHURN_API_URL = "https://churn-api-xxxx.onrender.com"
```

5. Deploy. Check build logs: dependencies should come from `src/ui/requirements.txt`,
   which references `requirements-ui.lock`. They should not use the root `uv.lock`
   containing the development/training stack.
6. Open the app's `*.streamlit.app` URL. Load sample customers and assess risk.
   Check one customer and CSV/Excel upload, validation, scoring and downloads.

Use the public HTTPS backend URL. `localhost` and `http://api:8000` only work in
their respective local setups. Locally, the existing `CHURN_API_URL` environment
variable takes precedence over Streamlit secrets; the default is localhost:8000.
Every UI scoring path uses the same configuration. No frontend Dockerfile is used
by Community Cloud, and no browser CORS change is needed for server-to-server calls.

## 4. What to expect after deployment

- Users open the Streamlit URL; the Render URL serves the API and API documentation.
- Free Render services sleep after 15 idle minutes and take about a minute to wake.
  Portfolio readiness checks allow 120 seconds. If a first single prediction times
  out, retry after the API wakes. Open `/health` before a class demonstration.
- The previous 653 MB frontend Docker image is not uploaded to Streamlit Cloud.
  Python dependencies and running RAM requirements still apply on that platform.
- Image storage and running RAM are separate measurements. Check Render's memory
  graph while scoring before assuming a particular instance size is sufficient.
- Updating GitHub can rebuild both deployments. A backend URL change also requires
  updating Streamlit's secrets and restarting that app.

These files prepare the deployments; no cloud services have been created from this
workspace, and no current local services have been restarted.

Local verification: API deployment image built at 217 MB; 28 tests passed, including
native prediction parity and exported-bundle checks. Live checks passed for API
health/docs/single/batch/validation and Streamlit Secrets configuration for both
single and portfolio scoring. The Cloud requirements path also resolved correctly.

Official references (checked 2026-12-12):
[Streamlit dependency selection](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies),
[Streamlit secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management),
[Render Blueprints](https://render.com/docs/blueprint-spec),
[Render Docker](https://render.com/docs/docker),
[Render free services](https://render.com/docs/free).
