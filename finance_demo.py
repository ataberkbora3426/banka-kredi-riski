"""Ziyaretçinin yalnız kendi Streamlit oturumunda yaşayan TL bütçe demosu."""

from calendar import monthrange
from datetime import date, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from currency_utils import convert_cents, format_money
from finance_core import (
    Loan, annual_summary, budget_summary, build_schedule, default_budget,
    installment_status, loan_status, money_to_cents, monthly_due_date, sample_demo,
)


MONTH_NAMES = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")


def _reset_session():
    for key in list(st.session_state):
        if key.startswith("finance_") and key != "finance_reset":
            del st.session_state[key]


def _sync_reference_date():
    """Ay/yıl değişince referans gününü yeni ayın içinde, güvenle tutar."""
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
    previous = st.session_state.get("finance_as_of") or today
    anchor_day = st.session_state.get("finance_reference_day", previous.day)
    year = int(st.session_state.get("finance_view_year", today.year))
    month = int(st.session_state.get("finance_view_month", today.month))
    st.session_state["finance_as_of"] = date(year, month, min(anchor_day, monthrange(year, month)[1]))


def _remember_reference_day():
    selected = st.session_state.get("finance_as_of")
    if selected is not None:
        st.session_state["finance_reference_day"] = selected.day


def _budget_cents(budget):
    return {
        "income_cents": money_to_cents(budget["income"]),
        "fixed_expenses_cents": money_to_cents(budget["bills"]) + money_to_cents(budget["fixed"]),
        "living_expenses_cents": money_to_cents(budget["living"]),
    }


def _payment_frame(schedule, as_of, currency="TRY", try_per_unit=None):
    unit = "TL" if currency == "TRY" else currency
    amount_column = f"Tutar · {unit}"
    return pd.DataFrame([
        {"Ödendi": p.paid, "Vade": p.due_date, "Borç": p.loan_name,
         "Taksit": p.number, amount_column: convert_cents(p.amount_cents, currency, try_per_unit),
         "Durum": installment_status(p, as_of)}
        for p in schedule
    ], columns=["Ödendi", "Vade", "Borç", "Taksit", amount_column, "Durum"])


def _csv_name(value):
    # Kullanıcının girdiği adın elektronik tabloda formül olarak çalışmasını önler.
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def render_finance_demo(currency="TRY", try_per_unit=None):
    """app.py içindeki bütçe sekmesinden çağrılır; kalıcı veri yazmaz."""
    # Depolama ve girdiler daima TL; yalnız raporlar seçilen birimde gösterilir.
    money = lambda cents: format_money(cents, currency, try_per_unit)
    display_amount = lambda cents: convert_cents(cents, currency, try_per_unit)
    unit = "TL" if currency == "TRY" else currency
    amount_column = f"Tutar · {unit}"
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
    with st.container(key="finance_intro"):
        st.markdown(
            '<div class="kr-section-tag">KİŞİSEL FİNANS · SENTETİK DEMO</div>'
            '<h2 class="kr-section-title">Ayını planla. Vadelerini görünür kıl.</h2>'
            '<p class="kr-section-copy">Gelirini, giderlerini ve taksitlerini aynı yerde dene. '
            'Bir ödemeyi işaretlediğinde kalan planın nasıl değiştiğini gör.</p>',
            unsafe_allow_html=True,
        )
        st.info(
            "Örnek veriler · Düzenlemeler yalnız bu oturumda tutulur; kalıcı kaydedilmez. "
            "Girişler TL, raporlar seçtiğiniz para birimindedir."
        )
        year_column, month_column, date_column, reset_column = st.columns([1, 1.2, 1.6, 1.4])
        with year_column:
            view_year = st.number_input("Plan yılı", min_value=2000, max_value=2100, value=today.year, step=1, key="finance_view_year", on_change=_sync_reference_date)
        with month_column:
            view_month = st.selectbox("Bütçe ayı", options=list(range(1, 13)), index=today.month - 1, format_func=lambda month: MONTH_NAMES[month - 1], key="finance_view_month", on_change=_sync_reference_date)
        with date_column:
            first_day = date(view_year, view_month, 1)
            last_day = date(view_year, view_month, monthrange(view_year, view_month)[1])
            if "finance_as_of" not in st.session_state:
                st.session_state["finance_as_of"] = date(view_year, view_month, min(today.day, last_day.day))
            as_of = st.date_input("Vade değerlendirme tarihi", value=None, min_value=first_day, max_value=last_day, key="finance_as_of", on_change=_remember_reference_day)
        with reset_column:
            st.write("")
            st.button("Örnek senaryoyu sıfırla", key="finance_reset", on_click=_reset_session, width="stretch")
        st.caption("Yıl ve ay seçimi aylık bütçe profilini açar. Seçili ay içindeki değerlendirme tarihi yalnız vade durumunu belirler; ödeme işaretleri geçmiş işlem tarihçesi oluşturmaz.")

    if as_of is None:
        st.info("Vade durumlarını görmek için seçili ay içinde bir değerlendirme tarihi seçin.")
        return

    if "finance_loans" not in st.session_state:
        loans, paid_ids, budget = sample_demo(as_of)
        st.session_state["finance_loans"] = loans
        st.session_state["finance_paid_ids"] = paid_ids
        st.session_state["finance_budgets"] = {}
        st.session_state["finance_revision"] = 0

    if "finance_budgets" not in st.session_state:
        # Yayındaki önceki sürümün açık oturumu varsa mevcut aylık düzenlemeyi koru.
        st.session_state["finance_budgets"] = {
            as_of.strftime("%Y-%m"): dict(st.session_state.get("finance_budget", default_budget()))
        }
    for month in range(1, 13):
        month_key = f"{view_year:04d}-{month:02d}"
        if month_key not in st.session_state["finance_budgets"]:
            st.session_state["finance_budgets"][month_key] = default_budget()
    selected_month_key = f"{view_year:04d}-{view_month:02d}"
    loans = st.session_state["finance_loans"]
    paid_ids = st.session_state["finance_paid_ids"]
    budget = st.session_state["finance_budgets"][selected_month_key]
    schedule = build_schedule(loans, paid_ids)
    summary = budget_summary(schedule, as_of, **_budget_cents(budget))
    annual = annual_summary(schedule, view_year, {
        f"{view_year:04d}-{month:02d}": _budget_cents(st.session_state["finance_budgets"][f"{view_year:04d}-{month:02d}"])
        for month in range(1, 13)
    })

    with st.container(key="finance_overview"):
        stock_col, monthly_col, overdue_col, balance_col = st.columns(4)
        stock_col.metric("Ödenmemiş taksit toplamı", money(summary["unpaid_stock_cents"]))
        monthly_col.metric("Bu ay kalan taksitler", money(summary["monthly_unpaid_cents"]))
        overdue_col.metric("Gecikmiş taksitler", money(summary["overdue_cents"]), help="Vadesi referans tarihinden önce olan, ödendi işaretlenmemiş taksitler.")
        balance_col.metric("Aylık bütçe farkı", money(summary["balance_cents"]))
        st.caption(
            f"Seçili ayın toplam taksit planı: {money(summary['monthly_total_cents'])} · "
            f"Ödendi işaretli: {money(summary['monthly_paid_cents'])} · "
            f"Henüz ödenmemiş: {money(summary['monthly_unpaid_cents'])}"
        )
        st.caption(
            "Borç stoğu burada ödenmemiş planlı taksit tutarlarının toplamıdır; kalan anapara veya faiz dökümü değildir. "
            "Aylık bütçe farkı = ortalama aylık gelir − faturalar − diğer sabit giderler − yaşam giderleri − bu ayın tüm planlı taksitleri. "
            "Taksiti ödendi işaretlemek bu farkı değiştirmez. Önceki aylardan geciken ödemeler bu farka dahil değildir; ayrıca gösterilir. Bu bir hesap bakiyesi değildir."
        )

    budget_column, future_column = st.columns([1, 1.4], gap="large")
    with budget_column, st.container(key="finance_budget_panel"):
        st.subheader(f"{MONTH_NAMES[view_month - 1]} {view_year} bütçesi")
        st.caption("Her ayın gelir ve giderleri ayrı tutulur. Yeni aylar aynı sentetik başlangıç değerleriyle açılır; bir ayı düzenlemek diğer ayları değiştirmez.")
        st.caption(f"Kayıt birimi: TL · Aşağıdaki giriş alanları TL, raporlar {unit} cinsindedir.")
        with st.form("finance_budget_form"):
            income = st.number_input("Ortalama aylık net gelir · TL", min_value=0.0, max_value=1_000_000_000_000.0, value=budget["income"], step=1000.0, key=f"finance_income_{selected_month_key}")
            bills = st.number_input("Aylık fatura giderleri · TL", min_value=0.0, max_value=1_000_000_000_000.0, value=budget["bills"], step=100.0, key=f"finance_bills_{selected_month_key}", help="Elektrik, su, doğal gaz, internet gibi düzenli faturaların toplamı.")
            fixed = st.number_input("Diğer sabit giderler · TL", min_value=0.0, max_value=1_000_000_000_000.0, value=budget["fixed"], step=500.0, key=f"finance_fixed_{selected_month_key}", help="Örneğin kira. Taksitleri burada tekrar saymayın.")
            living = st.number_input("Diğer yaşam giderleri · TL", min_value=0.0, max_value=1_000_000_000_000.0, value=budget["living"], step=500.0, key=f"finance_living_{selected_month_key}", help="Market, ulaşım ve diğer değişken giderler. Yukarıdaki tutarları tekrar saymayın.")
            save_budget = st.form_submit_button("Bütçeyi güncelle", type="primary", key="finance_save_budget", width="stretch")
        if save_budget:
            candidate_budget = {"income": income, "bills": bills, "fixed": fixed, "living": living}
            try:
                for amount in candidate_budget.values():
                    money_to_cents(amount)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.session_state["finance_budgets"][selected_month_key] = candidate_budget
                st.rerun()

    with future_column, st.container(key="finance_future_panel"):
        st.subheader(f"Ocak–Aralık {view_year}")
        st.caption("Seçili yılın 12 aylık taksit planı. Ödenmiş ve henüz ödenmemiş tutarlar birlikte toplam aylık taksiti gösterir.")
        month_labels = [name[:3] for name in MONTH_NAMES]
        chart_rows = [
            {"Ay": month_labels[row["month"] - 1], "Durum": label, "Tutar": display_amount(row[field])}
            for row in annual
            for label, field in [("Ödenmemiş", "monthly_unpaid_cents"), ("Ödendi işaretli", "monthly_paid_cents")]
        ]
        st.vega_lite_chart(pd.DataFrame(chart_rows), {
            "mark": {"type": "bar", "cornerRadiusTopLeft": 3, "cornerRadiusTopRight": 3},
            "encoding": {
                "x": {"field": "Ay", "type": "ordinal", "sort": month_labels, "title": None, "axis": {"labelAngle": 0}},
                "y": {"field": "Tutar", "type": "quantitative", "stack": "zero", "title": f"Planlı taksit · {unit}", "scale": {"zero": True, "domainMin": 0}},
                "color": {"field": "Durum", "type": "nominal", "scale": {"domain": ["Ödenmemiş", "Ödendi işaretli"], "range": ["#117d73", "#c7dcd1"]}, "legend": {"orient": "bottom", "title": None}},
                "tooltip": [{"field": "Ay"}, {"field": "Durum"}, {"field": "Tutar", "format": ",.2f", "title": unit}],
            },
            "height": 245,
            "config": {"background": "transparent", "view": {"stroke": None}},
        }, width="stretch")
        upcoming = [p for p in schedule if not p.paid and as_of <= p.due_date <= as_of + timedelta(days=30)]
        st.write("**Önümüzdeki 30 gün**")
        if upcoming:
            st.dataframe(_payment_frame(upcoming, as_of, currency, try_per_unit).drop(columns=["Ödendi"]), hide_index=True, width="stretch", column_config={"Vade": st.column_config.DateColumn(format="DD.MM.YYYY"), amount_column: st.column_config.NumberColumn(format="localized")})
        else:
            st.success("Bu 30 günlük aralıkta ödenmemiş planlı taksit yok.")

    with st.container(key="finance_annual_budget"):
        st.subheader(f"{view_year} yıllık bütçe planı")
        st.caption("Ocak–Aralık gelir ve gider profilleri seçili ayın formundan ayrı ayrı düzenlenir. Her satır tam ay planıdır; günlük hesap bakiyesi değildir.")
        annual_frame = pd.DataFrame([{
            "Ay": MONTH_NAMES[row["month"] - 1],
            f"Gelir · {unit}": display_amount(row["income_cents"]),
            f"Fatura + sabit · {unit}": display_amount(row["fixed_expenses_cents"]),
            f"Yaşam · {unit}": display_amount(row["living_expenses_cents"]),
            f"Taksit planı · {unit}": display_amount(row["monthly_total_cents"]),
            f"Ödendi · {unit}": display_amount(row["monthly_paid_cents"]),
            f"Ödenmemiş · {unit}": display_amount(row["monthly_unpaid_cents"]),
            f"Bütçe farkı · {unit}": display_amount(row["balance_cents"]),
        } for row in annual])
        st.dataframe(annual_frame, hide_index=True, width="stretch", height=458, column_config={
            column: st.column_config.NumberColumn(format="localized")
            for column in annual_frame.columns if column != "Ay"
        })
        annual_export = annual_frame.copy()
        annual_export.insert(0, "Yıl", view_year)
        annual_export["Rapor para birimi"] = currency
        annual_export["1 rapor biriminin TL karşılığı"] = try_per_unit if currency != "TRY" else None
        annual_export["Kayıt para birimi"] = "TRY"
        st.download_button(
            "Yıllık bütçe planını CSV indir", data=annual_export.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"ornek-yillik-butce-{view_year}-{currency.lower()}.csv", mime="text/csv",
            key="finance_export_annual_csv", on_click="ignore",
        )

    st.divider()
    with st.container(key="finance_loan_overview"):
        st.subheader("Borçların görünümü")
        loan_rows = []
        for loan in loans:
            payments = [p for p in schedule if p.loan_id == loan.id]
            loan_rows.append({
                "Borç": loan.name, "Başlangıç": loan.start_date,
                "İlk vade": loan.first_due_date, "Son vade": loan.end_date,
                f"Taksit · {unit}": display_amount(loan.installment_cents),
                "Ödenen / toplam": f"{sum(p.paid for p in payments)} / {loan.installments}",
                f"Kalan plan · {unit}": display_amount(sum(p.amount_cents for p in payments if not p.paid)),
                "Durum": loan_status(loan, schedule, as_of),
            })
        st.dataframe(pd.DataFrame(loan_rows), hide_index=True, width="stretch", column_config={
            **{c: st.column_config.DateColumn(format="DD.MM.YYYY") for c in ["Başlangıç", "İlk vade", "Son vade"]},
            **{c: st.column_config.NumberColumn(format="localized") for c in [f"Taksit · {unit}", f"Kalan plan · {unit}"]},
        })
        st.caption("Son vade geçtiğinde borç otomatik kapanmaz. Yalnız bütün taksitleri ödendi işaretlenen borç 'Kapandı' görünür.")

    with st.expander("Yeni bir örnek borç veya taksit planı ekle"):
        st.caption("Yeni borç kayıtları TL olarak girilir. Para birimi seçimi mevcut ve yeni kayıtların yalnız rapor görünümünü dönüştürür.")
        with st.form("finance_add_loan_form", clear_on_submit=True):
            loan_name = st.text_input("Borç adı", value="", max_chars=80, placeholder="Örn. örnek araç taksiti", key="finance_loan_name")
            start_col, first_col = st.columns(2)
            start_date = start_col.date_input("Başlangıç tarihi", value=as_of, key="finance_loan_start")
            first_due = first_col.date_input("İlk taksitin vadesi", value=monthly_due_date(as_of, 1), key="finance_loan_first_due")
            count_col, amount_col = st.columns(2)
            count = count_col.number_input("Aylık taksit sayısı", min_value=1, max_value=120, value=12, step=1, key="finance_loan_count")
            amount = amount_col.number_input("Her taksitin sabit tutarı · TL", min_value=0.01, max_value=1_000_000_000_000.0, value=2500.0, step=100.0, key="finance_loan_amount")
            st.caption("Son vade otomatik hesaplanır. İlk vade ay sonundaysa bütün vadeler ay sonunda; değilse aynı gün numarasında olur. Kısa aylarda son güne iner, sonraki ay ilk gün numarasına döner.")
            add = st.form_submit_button("Taksit planını ekle", key="finance_add_loan", type="primary", width="stretch")
        if add:
            try:
                loan = Loan(uuid4().hex, loan_name.strip(), start_date, first_due, int(count), money_to_cents(amount))
                st.session_state["finance_loans"] = [*loans, loan]
                st.session_state["finance_revision"] += 1
                st.session_state["finance_notice"] = f"{loan.name} eklendi. Son vade: {loan.end_date:%d.%m.%Y}."
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    if notice := st.session_state.pop("finance_notice", None):
        st.success(notice)

    with st.container(key="finance_payment_calendar"):
        overdue = [p for p in schedule if not p.paid and p.due_date < as_of]
        st.subheader("Vadesi geçen işlemler")
        if overdue:
            st.caption(f"{len(overdue)} taksit · Toplam {money(summary['overdue_cents'])} · Ödeme işareti henüz verilmemiş.")
            st.dataframe(_payment_frame(overdue, as_of, currency, try_per_unit).drop(columns=["Ödendi"]), hide_index=True, width="stretch", column_config={"Vade": st.column_config.DateColumn(format="DD.MM.YYYY"), amount_column: st.column_config.NumberColumn(format="localized")})
        else:
            st.success("Referans tarihinden önce vadesi gelen ödenmemiş taksit yok.")
        st.subheader("Taksit takvimi ve ödeme durumu")
        st.caption("Ödendi kutularını değiştirerek dene; özetler otomatik güncellenir. Bu işaretler yalnız senaryonun kaydıdır, banka ödemesini doğrulamaz. Erken ödemeyi de işaretleyebilirsin.")
        edited = st.data_editor(
            _payment_frame(schedule, as_of, currency, try_per_unit), hide_index=True, num_rows="fixed",
            disabled=["Vade", "Borç", "Taksit", amount_column, "Durum"],
            column_config={
                "Ödendi": st.column_config.CheckboxColumn("Ödendi", required=True),
                "Vade": st.column_config.DateColumn(format="DD.MM.YYYY"),
                amount_column: st.column_config.NumberColumn(format="localized"),
            },
            width="stretch", height=385,
            key=f"finance_payments_{currency}_{st.session_state['finance_revision']}",
        )
        new_paid = {p.id for p, paid in zip(schedule, edited["Ödendi"].tolist()) if bool(paid)}
        if new_paid != set(paid_ids):
            st.session_state["finance_paid_ids"] = new_paid
            st.session_state["finance_revision"] += 1
            st.rerun()

        export = _payment_frame(schedule, as_of, currency, try_per_unit)
        export["Borç"] = export["Borç"].map(_csv_name)
        export["Rapor para birimi"] = currency
        export["1 rapor biriminin TL karşılığı"] = try_per_unit if currency != "TRY" else None
        export["Kayıt para birimi"] = "TRY"
        st.download_button(
            "Taksit takvimini CSV indir", data=export.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"ornek-taksit-plani-{as_of.isoformat()}-{currency.lower()}.csv", mime="text/csv",
            key="finance_export_csv", on_click="ignore",
        )
        st.caption("Bu ekran sabit taksitlerin basit takibidir; faiz, erken kapama, kredi uygunluğu veya bankacılık risk puanı hesaplamaz.")
