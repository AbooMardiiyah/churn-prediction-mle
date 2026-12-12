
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

For local use, Docker runs only the backend. Streamlit runs directly on your
computer in its own UI environment:

```bash
make start   # Build/start the single backend; remove the old frontend container
make ui      # In another terminal: install UI dependencies and run Streamlit
```

Open **http://localhost:8501**. The UI calls **http://localhost:8000**.
Stop the UI with **Ctrl+C** in its terminal, then run `make stop` to stop the backend.
`make build`, `make status`, and `make logs` manage the backend without creating a
second service. Running `make` lists the commands without starting anything.

There is one backend Dockerfile and one serving implementation,
`src/inference_pipeline/predict.py`. It uses the saved XGBoost CPU library directly
and prepares the same 29 model features. The API image is about 217 MB and excludes
Streamlit, Pandas, NumPy, SciPy, scikit-learn, notebooks, datasets, and training tools.
The small deployment bundle lives in `deploy/model/`.

Dependencies are separated by purpose:

| Environment | Editable inputs | Pinned installation file |
|---|---|---|
| API | `requirements-api.in` | `requirements-api.txt` |
| Streamlit UI | `src/ui/requirements.in` | `src/ui/requirements.txt` |
| Training/development | `pyproject.toml` | `uv.lock` |

The `.in` files list direct dependencies; generated `.txt` files include exact
versions and hashes. After changing runtime inputs, run `make lock` (requires uv).
The API builder installs only the pinned XGBoost CPU wheel to extract its native
libraries; its Python dependencies are not installed. The wheel's version and
accepted hashes are pinned in `Dockerfile`. uv and build dependencies stay outside
the final image. `make ui` uses `.venv-ui/`, separate from the training `.venv/`.

For cloud deployment, Render uses `Dockerfile`; Streamlit Community Cloud runs
`src/ui/app.py` with its adjacent `requirements.txt`. Set `CHURN_API_URL` in Streamlit
Secrets to the Render service's public HTTPS URL. See the
[deployment guide](docs/DEPLOYMENT_OPTIONS.md).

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
