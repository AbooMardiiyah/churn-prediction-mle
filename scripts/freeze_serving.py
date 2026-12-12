"""Pin the versions used by this environment before building the serving image."""
from importlib.metadata import version
from pathlib import Path

packages = ["fastapi", "uvicorn", "scikit-learn", "xgboost", "joblib"]
target = Path(__file__).resolve().parents[1] / "requirements-serving.txt"
target.write_text("-r requirements-common.txt\n" + "\n".join(
    f"{'xgboost-cpu' if name == 'xgboost' else name}=={version(name)}" for name in packages) + "\n")
print("Recorded this environment's serving versions in", target.name)
print("Shared versions remain in requirements-common.txt. Run python scripts/lock_runtime.py before rebuilding.")
