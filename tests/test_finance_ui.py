"""Aylık kayıtların ayrılığı ve para birimi görünümünün gerçek uygulamada kontrolü."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from currency_utils import format_money
from finance_core import build_schedule


class FinanceInteractionTests(unittest.TestCase):
    def app(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(list(app.exception))
        return app

    def test_monthly_budget_restores_values_without_changing_other_month(self):
        app = self.app()
        year = app.number_input(key="finance_view_year").value
        app.selectbox(key="finance_view_month").set_value(1).run()
        january = f"{year}-01"
        february = f"{year}-02"
        app.number_input(key=f"finance_income_{january}").set_value(70000.0)
        app.button(key="finance_save_budget").click().run()
        self.assertFalse(list(app.exception))
        self.assertEqual(app.session_state["finance_budgets"][january]["income"], 70000.0)
        self.assertEqual(app.session_state["finance_budgets"][february]["income"], 65000.0)
        app.selectbox(key="finance_view_month").set_value(2).run()
        self.assertEqual(app.number_input(key=f"finance_income_{february}").value, 65000.0)
        app.selectbox(key="finance_view_month").set_value(1).run()
        self.assertFalse(list(app.exception))
        self.assertEqual(app.number_input(key=f"finance_income_{january}").value, 70000.0)
        annual = next(d.value for d in app.dataframe if "Gelir · TL" in d.value.columns)
        self.assertEqual(len(annual), 12)
        self.assertEqual(annual.iloc[0]["Gelir · TL"], 70000.0)

    def test_usd_reporting_changes_display_without_changing_tl_records_or_model(self):
        app = self.app()
        loans = list(app.session_state["finance_loans"])
        budgets = deepcopy(app.session_state["finance_budgets"])
        schedule = build_schedule(loans, app.session_state["finance_paid_ids"])
        stock = sum(p.amount_cents for p in schedule if not p.paid)
        app.session_state["currency_rate_source"] = "Kendi senaryo kurum"
        app.session_state["currency_manual_rate_USD"] = 40.0
        app.selectbox(key="currency_display").set_value("USD").run()
        self.assertFalse(list(app.exception))
        metrics = {m.label: m.value for m in app.metric}
        self.assertEqual(metrics["Ödenmemiş taksit toplamı"], format_money(stock, "USD", 40))
        self.assertEqual(app.session_state["finance_loans"], loans)
        self.assertEqual(app.session_state["finance_budgets"], budgets)
        annual = next(d.value for d in app.dataframe if "Gelir · USD" in d.value.columns)
        self.assertEqual(len(annual), 12)
        self.assertEqual(app.number_input(key="limit_bal").value, 140000.0)
        app.number_input(key="currency_manual_rate_USD").set_value(80.0).run()
        self.assertFalse(list(app.exception))
        metrics = {m.label: m.value for m in app.metric}
        self.assertEqual(metrics["Ödenmemiş taksit toplamı"], format_money(stock, "USD", 80))
        self.assertEqual(app.session_state["finance_loans"], loans)
        for currency, rate in [("EUR", 50.0), ("JPY", 0.25)]:
            app.session_state[f"currency_manual_rate_{currency}"] = rate
            app.selectbox(key="currency_display").set_value(currency).run()
            self.assertFalse(list(app.exception))
            metrics = {m.label: m.value for m in app.metric}
            self.assertEqual(metrics["Ödenmemiş taksit toplamı"], format_money(stock, currency, rate))
            self.assertTrue(any(f"Gelir · {currency}" in d.value.columns for d in app.dataframe))
            self.assertEqual(app.session_state["finance_loans"], loans)

    def test_cleared_reference_date_can_be_restored_by_month_selection(self):
        app = self.app()
        app.date_input(key="finance_as_of").set_value(None).run()
        self.assertFalse(list(app.exception))
        month = app.selectbox(key="finance_view_month").value
        next_month = month % 12 + 1
        app.selectbox(key="finance_view_month").set_value(next_month).run()
        self.assertFalse(list(app.exception))
        self.assertEqual(app.date_input(key="finance_as_of").value.month, next_month)

    def test_new_visitor_does_not_inherit_another_sessions_budget(self):
        first = self.app()
        year = first.number_input(key="finance_view_year").value
        month = first.selectbox(key="finance_view_month").value
        key = f"{year}-{month:02d}"
        first.number_input(key=f"finance_income_{key}").set_value(99000.0)
        first.button(key="finance_save_budget").click().run()
        self.assertEqual(first.session_state["finance_budgets"][key]["income"], 99000.0)
        second = self.app()
        self.assertEqual(second.session_state["finance_budgets"][key]["income"], 65000.0)


if __name__ == "__main__":
    unittest.main()
