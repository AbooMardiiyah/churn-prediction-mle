"""Remove package test suites and Jupyter assets unused by this deployed app."""
from pathlib import Path
import shutil
import sysconfig

root = Path(sysconfig.get_paths()["purelib"])
removed = 0
for name in ("numpy", "pandas", "scipy", "sklearn", "pyarrow"):
    for directory in sorted((root / name).rglob("tests"), key=lambda path: len(path.parts), reverse=True):
        if directory.is_dir():
            removed += sum(path.stat().st_size for path in directory.rglob("*") if path.is_file())
            shutil.rmtree(directory)

# Streamlit renders its own map component; this is PyDeck's Jupyter integration.
notebook_assets = root / "pydeck" / "nbextension"
if notebook_assets.is_dir():
    removed += sum(path.stat().st_size for path in notebook_assets.rglob("*") if path.is_file())
    shutil.rmtree(notebook_assets)

print(f"Removed {removed / 1024 ** 2:.1f} MiB of tests and unused notebook assets.")
