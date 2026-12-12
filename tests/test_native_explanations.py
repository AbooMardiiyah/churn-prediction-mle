"""Check native XGBoost TreeSHAP against the previous explanation implementation."""
import json

import numpy as np
import pandas as pd
import pytest
from xgboost import DMatrix

from src.feature_pipeline.preprocess import clean, transform_features
from src.inference_pipeline.predict import Predictor
from src.utils.paths import PROJECT_ROOT, RAW_DIR


def test_native_contributions_match_shap_on_evaluation_customers():
    shap = pytest.importorskip("shap")  # Training/test dependency, excluded from serving.
    predictor = Predictor()
    customers = pd.read_csv(RAW_DIR / "eval.csv").head(100)
    features = transform_features(clean(customers), predictor.encoder, predictor.columns)
    expected = shap.TreeExplainer(
        predictor.model, model_output="raw", feature_perturbation="tree_path_dependent"
    )(features)
    actual = predictor.model.get_booster().predict(DMatrix(features), pred_contribs=True)
    np.testing.assert_allclose(actual[:, :-1], expected.values, atol=1e-6)
    np.testing.assert_allclose(actual[:, -1], expected.base_values, atol=1e-6)
    probability = predictor.model.predict_proba(features)[:, 1]
    np.testing.assert_allclose(1 / (1 + np.exp(-actual.sum(axis=1))), probability, atol=1e-5)


def test_prediction_contract_and_single_batch_consistency():
    records = json.loads((PROJECT_ROOT / "examples/batch.json").read_text())["customers"]
    predictor = Predictor()
    batch = predictor.predict(records)
    for record, result in zip(records, batch):
        assert predictor.predict([record])[0] == result
        assert result["prediction"] == int(result["churn_probability"] >= result["threshold"])
        assert 0 <= result["churn_probability"] <= 1
        assert len(result["top_risk_factors"]) <= 3
        assert all(factor["shap_log_odds"] > 0 for factor in result["top_risk_factors"])
