
# Churn Prediction (end to end)

Predict which telecom customers are likely to cancel, and turn that into something a retention team can use.

The project is built in public, week by week: notebooks first, then production-style Python modules, tests, an API,
a UI, and finally deployment. The structure follows the "production-ready ML" approach from The Neural Maze.

## Where we are

| Week | Topic | Status |
|---|---|---|
| 1 | Project setup, data download, split, EDA | ✅ `notebooks/00_data_split.ipynb`, `notebooks/01_EDA_cleaning.ipynb` |
| 2 | Validation (Great Expectations), cleaning, feature engineering | ⏳ |
| 3 | Baselines and imbalance | ⏳ |
| 4 | XGBoost, tuning (Optuna), tracking (MLflow) | ⏳ |
| 5 | Inference pipeline and FastAPI | ⏳ |
| 6 | UI and first deployment | ⏳ |
| 7 | Docker, AWS | ⏳ |
| 8 | CI/CD, monitoring | ⏳ |

## Quick start

You need [uv](https://docs.astral.sh/uv/) and Git. No other setup.

```bash
git clone <this-repo-url>
cd churn-prediction-mle

uv sync                                   # creates .venv and installs everything from uv.lock
uv run python -m ipykernel install --user --name churn-mle --display-name "Python (churn-mle)"

uv run python -m src.feature_pipeline.load   # downloads the dataset from Kaggle into data/raw/
uv run pytest                                # run the tests
```

Then open the notebooks in VS Code or Jupyter and select the **Python (churn-mle)** kernel.
Run `00_data_split.ipynb` first, then `01_EDA_cleaning.ipynb`.

If the Kaggle download is blocked on your network, download the CSV by hand from
<https://www.kaggle.com/datasets/blastchar/telco-customer-churn> and save it as `data/raw/telco_churn.csv`.

## Customer retention workspace (Streamlit)

Deploy the Streamlit UI on Community Cloud and the smaller API on Render from this
same repository: [step-by-step deployment guide](docs/DEPLOYMENT_OPTIONS.md).

The UI supports CSV and Excel (`.xlsx`) uploads, data validation, customer risk scores,
portfolio filters, model explanations, result exports, and an individual customer form.
Predictions come from FastAPI: `/predict` for individuals and `/batch` for uploaded
customers. Larger files are sent in groups of up to 100 customers. Completed batches
are retained when a later request fails, so retrying assesses only the remaining records.

From the project root, use Make to manage the frontend and API with Docker:

```bash
make start   # Build and start both services in the background
make stop    # Stop both services
make status  # Show service status
make logs    # Follow logs; Ctrl+C exits the log viewer
make build   # Build images without starting services
make lock    # Regenerate Docker dependency locks after editing requirements
```

Running `make` or `make help` lists the commands without starting anything.

Open **http://localhost:8501**. One multi-stage `Dockerfile` builds the `api` and
`frontend` targets. Both inherit the same pinned common dependency layer; each adds
only its own runtime packages. Compose sets `CHURN_API_URL=http://api:8000` and waits
for a healthy API. See the [short implementation guide](docs/SHARED_DOCKER_DEPENDENCIES.md).

Serving uses XGBoost's native TreeSHAP contributions, preserving the explanation
response without deploying standalone SHAP, Numba, or LLVM. Training dependencies
remain available in the development environment. Final images omit package test
suites and PyDeck's Jupyter assets; Streamlit and its required runtime libraries remain.

Runtime inputs live in `requirements-common.txt`, `requirements-serving.txt`, and
`requirements-ui.txt`. Docker installs their checked-in `.lock` files with hash checks.
After changing inputs, run `make lock` (requires `uv`), then
`make build`. The locks target Python 3.12 on Linux x86-64.

An optional native API image removes the scientific Python stack while retaining
the trained model and API contract. See the [size benchmark and opt-in commands](docs/LEAN_RUNTIME_BENCHMARK.md).
The default `make start` continues to use the standard API.

Cloud deployment uses `Dockerfile.api` and the exported JSON bundle in `deploy/model/`
for the native API. Streamlit Community Cloud uses `src/ui/app.py` with its adjacent
`requirements.txt`, and reads the public backend URL from `CHURN_API_URL` in Secrets.

Alternatively, run it locally from the project root:

```bash
uv pip install --python .venv/bin/python -r requirements-ui.txt
# Start the API in another terminal:
# .venv/bin/python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
.venv/bin/python -m streamlit run src/ui/app.py
```

Use **Explore sample data** to demonstrate the workspace, or download a CSV/Excel
template under **Upload customers**. The sample contains synthetic customer details,
and assessments use the actual prediction API. Customer records are sent for scoring
only when you click an assessment button. Workspace data and results stay in the current
browser session; refreshing clears session state. **Clear workspace** removes the data.
For a separately hosted API, set `CHURN_API_URL` before starting Streamlit (local default:
`http://127.0.0.1:8000`).

## Project layout

```
churn-prediction-mle/
├── configs/                 # YAML configs (validation rules, app settings)   [Week 2+]
├── data/                    # NOT in git. raw/ and processed/ are created by the code
├── models/                  # trained models and fitted encoders              [Week 3+]
├── notebooks/               # exploration, one notebook per step
├── src/
│   ├── utils/paths.py       # project root and data paths (works on any machine)
│   ├── feature_pipeline/    # load -> preprocess -> feature engineering
│   ├── training_pipeline/   # train, tune, evaluate                           [Week 3+]
│   ├── inference_pipeline/  # predict with saved artefacts                    [Week 5+]
│   └── api/                 # FastAPI service                                 [Week 5+]
├── tests/
└── pyproject.toml           # dependencies (managed with uv)
```

## Conventions

- **No hard-coded paths.** Everything comes from `src/utils/paths.py`, which finds the project root by locating `pyproject.toml`.
- **Data never goes to Git.** It is downloaded by code. See `.gitignore`.
- **Split first, explore after.** EDA only looks at the training split. The holdout set is used once, at the end.
- **Notebooks explore, `src/` ships.** Logic proven in a notebook moves into a tested module.
