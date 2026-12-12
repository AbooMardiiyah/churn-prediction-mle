"""Compare the dependency-light C API runtime with the existing Python runtime."""
import json

import numpy as np
import pandas as pd
import pytest
from xgboost import DMatrix
from xgboost.libpath import find_lib_path

from scripts.export_native_bundle import export_bundle
from src.api.schemas import Customer
from src.feature_pipeline.preprocess import clean, transform_features
from src.inference_pipeline.native import Predictor as NativePredictor, feature_rows
from src.inference_pipeline.predict import BUNDLE_DIR, Predictor
from src.utils.paths import RAW_DIR, PROJECT_ROOT


@pytest.fixture(scope="module")
def runtimes(tmp_path_factory):
    destination = tmp_path_factory.mktemp("native-bundle")
    export_bundle(BUNDLE_DIR, destination)
    return Predictor(), NativePredictor(destination, find_lib_path()[0])


@pytest.mark.parametrize("partition", ["train", "eval"])
def test_all_development_features_probabilities_and_contributions_match(runtimes, partition):
    reference, native = runtimes
    frame = clean(pd.read_csv(RAW_DIR / f"{partition}.csv")).drop(columns="Churn")
    records = [Customer.model_validate(record).model_dump() for record in frame.to_dict("records")]
    expected = transform_features(frame, reference.encoder, reference.columns)
    rows = feature_rows(records, native.columns, native.categories)
    np.testing.assert_allclose(rows, expected.to_numpy(dtype=float), atol=0, rtol=0)
    for start in range(0, len(records), 100):
        end = min(start + 100, len(records))
        probabilities, contributions = native.model.predict(rows[start:end])
        features = expected.iloc[start:end]
        expected_probability = reference.model.predict_proba(features)[:, 1]
        expected_contributions = reference.model.get_booster().predict(DMatrix(features), pred_contribs=True)
        np.testing.assert_allclose(probabilities, expected_probability, atol=1e-7, rtol=0)
        np.testing.assert_array_equal(np.asarray(probabilities) >= 0.5, expected_probability >= 0.5)
        np.testing.assert_allclose(contributions, expected_contributions, atol=1e-6, rtol=0)


def test_native_prediction_response_matches_existing_contract(runtimes):
    reference, native = runtimes
    records = json.loads((PROJECT_ROOT / "examples/batch.json").read_text())["customers"]
    for before, after in zip(reference.predict(records), native.predict(records)):
        for field in ("customerID", "prediction", "threshold", "model_version"):
            assert after[field] == before[field]
        for field in ("churn_probability", "explanation_base_log_odds", "explanation_score_log_odds"):
            np.testing.assert_allclose(after[field], before[field], atol=1e-6)
        assert {factor["feature"] for factor in after["top_risk_factors"]} == {
            factor["feature"] for factor in before["top_risk_factors"]}


def test_native_rejects_duplicate_ids_and_invalid_numeric_input(runtimes):
    _, native = runtimes
    record = json.loads((PROJECT_ROOT / "examples/customer.json").read_text())
    with pytest.raises(ValueError, match="unique"):
        native.predict([record, record])
    with pytest.raises(ValueError):
        native.predict([{**record, "MonthlyCharges": float("nan")}])


def test_deployment_json_bundle_matches_the_fitted_source(runtimes):
    _, native = runtimes
    deployed = PROJECT_ROOT / "deploy/model"
    assert (deployed / "model.json").read_bytes() == (BUNDLE_DIR / "model.json").read_bytes()
    assert json.loads((deployed / "metadata.json").read_text()) == native.metadata
    assert json.loads((deployed / "feature_columns.json").read_text()) == native.columns
    assert json.loads((deployed / "encoder.json").read_text()) == {
        "format_version": 1, "categories": native.categories}
