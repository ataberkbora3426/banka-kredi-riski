"""Oturuma özel bütçe demosunun saf hesaplama işlevleri.

Tutarlar kuruş cinsinden tam sayıdır. Kalan anapara/faiz hesaplanmaz:
borç toplamı yalnızca işaretlenmemiş, planlı taksitlerin toplamıdır.
"""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable


@dataclass(frozen=True)
class Loan:
    id: str
    name: str
    start_date: date
    first_due_date: date
    installments: int
    installment_cents: int

    def __post_init__(self):
        if not self.id or not self.name.strip():
            raise ValueError("Borç adı boş bırakılamaz.")
        if self.first_due_date < self.start_date:
            raise ValueError("İlk taksit tarihi başlangıç tarihinden önce olamaz.")
        if not isinstance(self.installments, int) or isinstance(self.installments, bool) or not 1 <= self.installments <= 120:
            raise ValueError("Taksit sayısı 1–120 arasında tam sayı olmalıdır.")
        if not isinstance(self.installment_cents, int) or isinstance(self.installment_cents, bool) or self.installment_cents <= 0:
            raise ValueError("Taksit tutarı pozitif kuruş olmalıdır.")

    @property
    def end_date(self):
        return monthly_due_date(self.first_due_date, self.installments - 1)


@dataclass(frozen=True)
class Installment:
    id: str
    loan_id: str
    loan_name: str
    number: int
    due_date: date
    amount_cents: int
    paid: bool = False


def money_to_cents(value):
    """Sonlu ve negatif olmayan bir TL tutarını kuruşa yuvarlar."""
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Geçerli bir tutar girin.") from None
    if not amount.is_finite() or amount < 0:
        raise ValueError("Tutar sonlu ve negatif olmayan bir sayı olmalıdır.")
    if amount > Decimal("1000000000000"):
        raise ValueError("Bu demoda her tutar en fazla 1 trilyon TL olabilir.")
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def monthly_due_date(anchor: date, offset: int):
    """Her tarihi ilk vade gününe göre üretir; ay sonunu ay sonunda tutar.

    30 Ocak → 28 Şubat → 30 Mart; 31 Ocak → 28 Şubat → 31 Mart.
    İlk vade 30 Nisan ise ay sonu olduğu için sonraki vade 31 Mayıs'tır.
    """
    if not isinstance(offset, int) or isinstance(offset, bool):
        raise ValueError("Ay farkı tam sayı olmalıdır.")
    month_index = anchor.year * 12 + anchor.month - 1 + offset
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    last_day = monthrange(year, month)[1]
    is_month_end = anchor.day == monthrange(anchor.year, anchor.month)[1]
    return date(year, month, last_day if is_month_end else min(anchor.day, last_day))


def build_schedule(loans: Iterable[Loan], paid_ids=()):
    paid = set(paid_ids)
    result = []
    seen = set()
    for loan in loans:
        if loan.id in seen:
            raise ValueError("Borç kimlikleri benzersiz olmalıdır.")
        seen.add(loan.id)
        for number in range(1, loan.installments + 1):
            payment_id = f"{loan.id}:{number}"
            result.append(Installment(
                id=payment_id, loan_id=loan.id, loan_name=loan.name,
                number=number,
                due_date=monthly_due_date(loan.first_due_date, number - 1),
                amount_cents=loan.installment_cents, paid=payment_id in paid,
            ))
    return sorted(result, key=lambda p: (p.due_date, p.loan_name, p.number))


def installment_status(payment: Installment, as_of: date):
    if payment.paid:
        return "Ödendi"
    if payment.due_date < as_of:
        return "Gecikmiş"
    if payment.due_date == as_of:
        return "Bugün vadeli"
    return "Bekliyor"


def loan_status(loan: Loan, schedule: Iterable[Installment], as_of: date):
    payments = [p for p in schedule if p.loan_id == loan.id]
    if len(payments) != loan.installments:
        raise ValueError("Borç için eksiksiz taksit planı gerekir.")
    if all(p.paid for p in payments):
        return "Kapandı"
    if loan.end_date < as_of:
        return "Vadesi doldu · açık"
    if any(not p.paid and p.due_date < as_of for p in payments):
        return "Gecikmiş taksit var"
    return "Devam ediyor"


def budget_summary(schedule, as_of, income_cents, fixed_expenses_cents, living_expenses_cents):
    """Seçili ayın bütün planlı taksitleriyle aylık bütçe farkını hesaplar.

    Ödeme işareti nakit yaratmaz: tam ay bütçe farkı, taksit ödendiğinde
    değişmez. Henüz ödenmemiş tutarlar ayrıca döndürülür.
    """
    for amount in (income_cents, fixed_expenses_cents, living_expenses_cents):
        if not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:
            raise ValueError("Bütçe tutarları negatif olmayan tam sayı kuruş olmalıdır.")
    schedule = list(schedule)
    this_month = [p for p in schedule if (p.due_date.year, p.due_date.month) == (as_of.year, as_of.month)]
    unpaid = [p for p in schedule if not p.paid]
    monthly_total = sum(p.amount_cents for p in this_month)
    monthly_unpaid = sum(p.amount_cents for p in this_month if not p.paid)
    return {
        "income_cents": income_cents,
        "fixed_expenses_cents": fixed_expenses_cents,
        "living_expenses_cents": living_expenses_cents,
        "monthly_total_cents": monthly_total,
        "monthly_paid_cents": sum(p.amount_cents for p in this_month if p.paid),
        "monthly_unpaid_cents": monthly_unpaid,
        "unpaid_stock_cents": sum(p.amount_cents for p in unpaid),
        "overdue_cents": sum(p.amount_cents for p in unpaid if p.due_date < as_of),
        "overdue_count": sum(1 for p in unpaid if p.due_date < as_of),
        "balance_cents": income_cents - fixed_expenses_cents - living_expenses_cents - monthly_total,
    }


def annual_summary(schedule, year, budgets):
    """Ocak–Aralık için birbirinden bağımsız aylık bütçe profillerini hesaplar.

    budgets: YYYY-MM anahtarı → income_cents, fixed_expenses_cents,
    living_expenses_cents alanları. Girdi profillerini değiştirmez.
    """
    schedule = list(schedule)
    rows = []
    for month in range(1, 13):
        month_key = f"{year:04d}-{month:02d}"
        if month_key not in budgets:
            raise ValueError(f"{month_key} için aylık bütçe profili gerekir.")
        summary = budget_summary(schedule, date(year, month, 1), **budgets[month_key])
        rows.append({
            "year": year, "month": month, "month_key": month_key,
            **{key: summary[key] for key in (
                "income_cents", "fixed_expenses_cents", "living_expenses_cents",
                "monthly_total_cents", "monthly_paid_cents", "monthly_unpaid_cents", "balance_cents",
            )},
        })
    return rows


def default_budget():
    """Her ay için yeni, bağımsız bir sentetik başlangıç profili döndürür."""
    return {"income": 65_000.0, "bills": 4_500.0, "fixed": 17_000.0, "living": 13_000.0}


def sample_demo(as_of: date):
    """Gerçek kişiye ait olmayan, tarihe göre yenilenen üç örnek borç."""
    current_first = date(as_of.year, as_of.month, 1)
    first_due = monthly_due_date(current_first, -2).replace(day=10)
    loans = [
        Loan("demo-ihtiyac", "Örnek ihtiyaç kredisi", monthly_due_date(first_due, -1), first_due, 12, 850_000),
        Loan("demo-taksit", "Örnek alışveriş taksiti", current_first, current_first.replace(day=25), 6, 325_000),
        Loan("demo-kapali", "Tamamlanan örnek borç", monthly_due_date(current_first, -6), monthly_due_date(current_first, -5).replace(day=5), 3, 210_000),
    ]
    paid_ids = {"demo-ihtiyac:1", *(f"demo-kapali:{number}" for number in range(1, 4))}
    return loans, paid_ids, default_budget()
