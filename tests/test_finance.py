"""Bütçe demosunun tarih, toplam ve ödeme kuralları için anlamlı kontroller."""

from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from finance_core import (Loan, annual_summary, budget_summary, build_schedule, default_budget,
                         installment_status, loan_status, money_to_cents, monthly_due_date, sample_demo)


class FinanceTests(unittest.TestCase):
    def test_anchored_day_survives_short_month_and_leap_year(self):
        anchor = date(2023, 1, 30)
        self.assertEqual(monthly_due_date(anchor, 1), date(2023, 2, 28))
        self.assertEqual(monthly_due_date(anchor, 2), date(2023, 3, 30))
        self.assertEqual(monthly_due_date(date(2024, 1, 31), 1), date(2024, 2, 29))
        self.assertEqual(monthly_due_date(date(2024, 2, 29), 1), date(2024, 3, 31))
        self.assertEqual(monthly_due_date(date(2024, 4, 30), 1), date(2024, 5, 31))

    def test_schedule_amounts_and_end_date(self):
        loan = Loan("a", "Örnek", date(2024, 1, 1), date(2024, 1, 31), 3, 123_45)
        plan = build_schedule([loan], {"a:1"})
        self.assertEqual([p.due_date for p in plan], [date(2024, 1, 31), date(2024, 2, 29), date(2024, 3, 31)])
        self.assertEqual(sum(p.amount_cents for p in plan), 37_035)
        self.assertEqual(sum(p.amount_cents for p in plan if not p.paid), 24_690)
        self.assertEqual(loan.end_date, date(2024, 3, 31))

    def test_due_today_is_not_overdue_and_paid_is_not_overdue(self):
        loan = Loan("a", "Örnek", date(2024, 1, 1), date(2024, 1, 10), 3, 10_000)
        plan = build_schedule([loan], {"a:1"})
        today = date(2024, 2, 10)
        self.assertEqual([installment_status(p, today) for p in plan], ["Ödendi", "Bugün vadeli", "Bekliyor"])
        self.assertEqual(budget_summary(plan, today, 0, 0, 0)["overdue_cents"], 0)
        self.assertEqual(budget_summary(plan, date(2024, 2, 11), 0, 0, 0)["overdue_cents"], 10_000)

    def test_end_date_does_not_close_unpaid_loan(self):
        loan = Loan("a", "Örnek", date(2024, 1, 1), date(2024, 1, 10), 2, 10_000)
        later = date(2024, 3, 1)
        self.assertEqual(loan_status(loan, build_schedule([loan], {"a:1"}), later), "Vadesi doldu · açık")
        self.assertEqual(loan_status(loan, build_schedule([loan], {"a:1", "a:2"}), later), "Kapandı")

    def test_monthly_balance_uses_all_monthly_plan_and_is_unchanged_by_payment(self):
        loan = Loan("a", "Örnek", date(2024, 1, 1), date(2024, 1, 10), 3, 100_000)
        plan = build_schedule([loan])
        summary = budget_summary(plan, date(2024, 2, 15), 1_000_000, 200_000, 150_000)
        self.assertEqual(summary["balance_cents"], 550_000)
        self.assertEqual(summary["monthly_unpaid_cents"], 100_000)
        self.assertEqual(summary["overdue_cents"], 200_000)
        self.assertEqual(summary["unpaid_stock_cents"], 300_000)
        paid_summary = budget_summary(build_schedule([loan], {"a:2"}), date(2024, 2, 15), 1_000_000, 200_000, 150_000)
        self.assertEqual(paid_summary["balance_cents"], summary["balance_cents"])
        self.assertEqual(paid_summary["monthly_paid_cents"], 100_000)

    def test_money_and_input_validation(self):
        self.assertEqual(money_to_cents("12.345"), 1235)
        for bad in ("NaN", "Infinity", -1, "1e100"):
            with self.assertRaises(ValueError):
                money_to_cents(bad)
        with self.assertRaises(ValueError):
            Loan("a", "Örnek", date(2024, 2, 1), date(2024, 1, 1), 12, 10_000)
        with self.assertRaises(ValueError):
            Loan("a", "Örnek", date(2024, 1, 1), date(2024, 1, 1), 0, 10_000)

    def test_demo_contains_closed_and_overdue_plans(self):
        as_of = date(2026, 12, 14)
        loans, paid, budget = sample_demo(as_of)
        plan = build_schedule(loans, paid)
        statuses = [loan_status(loan, plan, as_of) for loan in loans]
        self.assertIn("Kapandı", statuses)
        self.assertIn("Gecikmiş taksit var", statuses)
        self.assertGreater(budget["income"], 0)

    def test_annual_plan_has_twelve_separate_months_and_correct_budgets(self):
        loan = Loan("a", "Yıllık plan", date(2024, 1, 1), date(2024, 1, 31), 12, 100_000)
        plan = build_schedule([loan], {"a:1"})
        budgets = {f"2024-{month:02d}": {
            "income_cents": 1_000_000,
            "fixed_expenses_cents": 200_000,
            "living_expenses_cents": 150_000,
        } for month in range(1, 13)}
        budgets["2024-02"]["income_cents"] = 1_200_000
        year = annual_summary(plan, 2024, budgets)
        self.assertEqual([row["month"] for row in year], list(range(1, 13)))
        self.assertEqual(year[0]["balance_cents"], 550_000)
        self.assertEqual(year[1]["balance_cents"], 750_000)
        self.assertEqual(year[2]["income_cents"], 1_000_000)
        self.assertEqual(sum(row["monthly_total_cents"] for row in year), 1_200_000)
        self.assertEqual(year[0]["monthly_paid_cents"], 100_000)
        self.assertEqual(year[0]["monthly_unpaid_cents"], 0)
        self.assertEqual(year[1]["monthly_unpaid_cents"], 100_000)
        self.assertEqual(budgets["2024-01"]["income_cents"], 1_000_000)

    def test_default_profiles_are_independent(self):
        january = default_budget()
        february = default_budget()
        january["income"] = 80_000
        self.assertEqual(february["income"], 65_000)
        self.assertNotEqual(january, february)


if __name__ == "__main__":
    unittest.main()
