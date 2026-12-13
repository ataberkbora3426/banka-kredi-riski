"""Gerçek model paketiyle tahmin ve arayüz davranışını denetleyen kontroller."""

from pathlib import Path
import sys
import unittest

import numpy as np
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from risk_core import build_frame, get_active_features, load_bundle, predict_risk


class ModelContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_bundle(ROOT / "kredi_riski_model.joblib")
        cls.features = get_active_features(cls.bundle)

    def defaults(self):
        return {c: self.bundle["defaults"][c] for c in self.features}

    def test_interface_matches_the_exported_feature_contract(self):
        self.assertEqual(len(self.features), 19)
        self.assertFalse({"AGE", "SEX", "EDUCATION", "MARRIAGE"} & set(self.features))
        frame = build_frame(self.bundle, self.defaults())
        self.assertEqual(list(frame.columns), self.bundle["input_columns"])
        self.assertEqual(frame.shape, (1, 23))

    def test_prediction_matches_the_original_pipeline(self):
        frame = build_frame(self.bundle, self.defaults())
        model = self.bundle["pipeline"]
        expected = model.predict_proba(frame)[0, list(model.classes_).index(1)]
        actual = predict_risk(self.bundle, self.defaults())
        self.assertAlmostEqual(actual, float(expected), places=12)
        self.assertAlmostEqual(actual, 0.10924708677662498, places=10)

    def test_negative_bill_is_valid_but_negative_payment_is_rejected(self):
        values = self.defaults()
        values["BILL_AMT1"] = -1000.0
        self.assertTrue(np.isfinite(predict_risk(self.bundle, values)))
        values["PAY_AMT1"] = -1.0
        with self.assertRaises(ValueError):
            predict_risk(self.bundle, values)

    def test_nonfinite_and_unsupported_codes_are_rejected(self):
        for column, value in [("LIMIT_BAL", 0), ("BILL_AMT1", float("nan")),
                              ("PAY_AMT1", float("inf")), ("PAY_0", 99)]:
            with self.subTest(column=column, value=value):
                values = self.defaults()
                values[column] = value
                with self.assertRaises(ValueError):
                    predict_risk(self.bundle, values)


class DashboardInteractionTests(unittest.TestCase):
    def test_threshold_changes_class_without_changing_probability_or_validation(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(list(app.exception))
        self.assertEqual(len(app.number_input), 13)
        self.assertEqual(len(app.selectbox), 6)

        def saved_table():
            return next(d.value for d in app.dataframe if "FN · Kaçan temerrüt" in d.value.columns)

        original_table = saved_table().copy()
        app.button[0].click().run()
        self.assertFalse(list(app.exception))
        metrics = {m.label: m.value for m in app.metric}
        probability = metrics["Tahmini temerrüt olasılığı"]
        self.assertEqual(metrics["Model sınıfı"], "0")

        app.slider[0].set_value(0.05).run()
        self.assertFalse(list(app.exception))
        metrics = {m.label: m.value for m in app.metric}
        self.assertEqual(metrics["Tahmini temerrüt olasılığı"], probability)
        self.assertEqual(metrics["Model sınıfı"], "1")
        self.assertTrue(saved_table().equals(original_table))

    def test_negative_bill_scenario_can_be_submitted(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        app.number_input(key="bill_1").set_value(-1000.0)
        app.button[0].click().run()
        self.assertFalse(list(app.exception))
        self.assertFalse(list(app.error))
        self.assertTrue(any(m.label == "Tahmini temerrüt olasılığı" for m in app.metric))


if __name__ == "__main__":
    unittest.main()
