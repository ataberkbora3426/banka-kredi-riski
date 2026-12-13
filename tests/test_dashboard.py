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
        ml_number_keys = {
            "limit_bal", *(f"bill_{i}" for i in range(1, 7)),
            *(f"payment_{i}" for i in range(1, 7)),
        }
        ml_status_keys = {f"status_{i}" for i in range(1, 7)}
        self.assertEqual(
            {widget.key for widget in app.number_input if widget.key in ml_number_keys},
            ml_number_keys,
        )
        self.assertEqual(
            {widget.key for widget in app.selectbox if widget.key in ml_status_keys},
            ml_status_keys,
        )

        def saved_table():
            return next(d.value for d in app.dataframe if "FN · Kaçan temerrüt" in d.value.columns)

        original_table = saved_table().copy()
        app.button(key="calculate_risk").click().run()
        self.assertFalse(list(app.exception))
        metrics = {m.label: m.value for m in app.metric}
        probability = metrics["Tahmini temerrüt olasılığı"]
        self.assertEqual(metrics["Model sınıfı"], "0")

        app.slider(key="risk_threshold").set_value(0.05).run()
        self.assertFalse(list(app.exception))
        metrics = {m.label: m.value for m in app.metric}
        self.assertEqual(metrics["Tahmini temerrüt olasılığı"], probability)
        self.assertEqual(metrics["Model sınıfı"], "1")
        self.assertTrue(saved_table().equals(original_table))

    def test_negative_bill_scenario_can_be_submitted(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        app.number_input(key="bill_1").set_value(-1000.0)
        app.button(key="calculate_risk").click().run()
        self.assertFalse(list(app.exception))
        self.assertFalse(list(app.error))
        self.assertTrue(any(m.label == "Tahmini temerrüt olasılığı" for m in app.metric))

    def test_synthetic_presets_replace_result_and_fill_the_same_inputs(self):
        bundle = load_bundle(ROOT / "kredi_riski_model.joblib")
        features = get_active_features(bundle)
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()

        def checked_result():
            self.assertFalse(list(app.exception))
            self.assertFalse(list(app.error))
            result = app.session_state["last_scenario"]
            values = dict(result["values"])
            self.assertEqual(set(values), set(features))
            self.assertTrue(str(result["source"]).strip())
            self.assertAlmostEqual(
                result["probability"], predict_risk(bundle, values), places=12
            )
            limit_widget = next(
                widget for widget in app.number_input
                if widget.label.startswith("Kredi limiti")
            )
            self.assertEqual(limit_widget.value, values["LIMIT_BAL"])
            for i, pay_column in enumerate(
                ["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"], start=1
            ):
                self.assertEqual(app.number_input(key=f"bill_{i}").value, values[f"BILL_AMT{i}"])
                self.assertEqual(app.number_input(key=f"payment_{i}").value, values[f"PAY_AMT{i}"])
                self.assertEqual(app.selectbox(key=f"status_{i}").value, values[pay_column])
            metrics = {metric.label: metric.value for metric in app.metric}
            self.assertEqual(
                metrics["Tahmini temerrüt olasılığı"],
                f"%{100 * result['probability']:.1f}",
            )
            return {"values": values, "probability": result["probability"], "source": result["source"]}

        app.button(key="preset_median").click().run()
        median = checked_result()
        self.assertAlmostEqual(median["probability"], 0.10924708677662498, places=10)

        app.button(key="preset_delay").click().run()
        delayed = checked_result()
        changed_columns = {
            column for column in features
            if delayed["values"][column] != median["values"][column]
        }
        self.assertEqual(changed_columns, {"PAY_0", "PAY_2"})
        self.assertEqual(delayed["values"]["PAY_0"], 2)
        self.assertEqual(delayed["values"]["PAY_2"], 2)
        self.assertNotEqual(delayed["source"], median["source"])

        # Önceki örneğin sonucu ve girdileri medyan senaryoya birlikte dönmeli.
        app.button(key="preset_median").click().run()
        restored = checked_result()
        self.assertEqual(restored, median)


if __name__ == "__main__":
    unittest.main()
