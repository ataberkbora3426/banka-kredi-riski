"""Kredi riski ve bütçe planlamasını anlatan etkileşimli portföy demosu."""

from pathlib import Path

import pandas as pd
import streamlit as st

from finance_demo import render_finance_demo
from currency_ui import render_currency_controls
from risk_core import (
    MODEL_FILENAME, PAY_COLUMNS, get_active_features, load_bundle, predict_risk,
)
from ui_components import (
    apply_design, render_footer, render_hero, render_risk_meter,
    render_threshold_comparison,
)


st.set_page_config(
    page_title="Kredi Riski Atölyesi · Ata Berk Bora",
    page_icon="📊",
    layout="wide",
)
apply_design()


@st.cache_resource(show_spinner=False)
def read_model(path, modified_time):
    # Model dosyası değişirse önbellek de yenilenir.
    return load_bundle(path)


def status_label(value):
    code = int(value)
    if code == -1:
        return "−1 · Zamanında ödeme"
    if code in (-2, 0):
        return f"{code} · Veri setindeki ek kod"
    if code == 9:
        return "9 · 9 ay veya daha fazla gecikme"
    return f"{code} · {code} ay gecikme"


def category_default(bundle, column, options):
    value = float(bundle["defaults"][column])
    return min(range(len(options)), key=lambda i: abs(float(options[i]) - value))


model_path = Path(__file__).resolve().parent / MODEL_FILENAME
try:
    bundle = read_model(str(model_path), model_path.stat().st_mtime_ns)
    active_features = get_active_features(bundle)
except FileNotFoundError:
    st.error(f"Model dosyası bulunamadı: {MODEL_FILENAME}")
    st.write("Model dosyasını app.py ile aynı klasöre ekleyip uygulamayı yeniden başlatın.")
    st.stop()
except Exception as exc:
    st.error("Model dosyası açılamadı.")
    st.write("README'deki ortam kurulumunu ve modelin dosya adını kontrol edin.")
    with st.expander("Hata ayrıntısı"):
        st.code(f"{type(exc).__name__}: {exc}")
    st.stop()

expected_features = {
    "LIMIT_BAL", *PAY_COLUMNS,
    *(f"BILL_AMT{i}" for i in range(1, 7)),
    *(f"PAY_AMT{i}" for i in range(1, 7)),
}
if set(active_features) != expected_features:
    st.error("Bu arayüz, kaydedilen modelin 19 kredi geçmişi girdisi için hazırlanmıştır.")
    st.stop()


def scenario_values(delayed=False):
    """Gerçek müşteri kaydı içermeyen, desteklenen kategorilerde örnek girdi."""
    values = {c: bundle["defaults"][c] for c in active_features}
    for column in PAY_COLUMNS:
        options = list(bundle["categories"][column])
        values[column] = options[category_default(bundle, column, options)]
    if delayed:
        for column in ("PAY_0", "PAY_2"):
            if 2 in bundle["categories"][column]:
                values[column] = 2
    return values


def fill_scenario(delayed=False):
    """Örnek düğmesi formu ve gösterilen sonucu aynı senaryoyla günceller."""
    values = scenario_values(delayed)
    st.session_state["limit_bal"] = float(values["LIMIT_BAL"])
    for i, column in enumerate(PAY_COLUMNS, start=1):
        st.session_state[f"bill_{i}"] = float(values[f"BILL_AMT{i}"])
        st.session_state[f"payment_{i}"] = float(values[f"PAY_AMT{i}"])
        st.session_state[f"status_{i}"] = values[column]
    st.session_state["last_scenario"] = {
        "probability": predict_risk(bundle, values),
        "values": dict(values),
        "source": "İki ayda gecikme örneği" if delayed else "Medyan başlangıç örneği",
    }


defaults = scenario_values()
st.session_state.setdefault("limit_bal", float(defaults["LIMIT_BAL"]))
for i, column in enumerate(PAY_COLUMNS, start=1):
    st.session_state.setdefault(f"bill_{i}", float(defaults[f"BILL_AMT{i}"]))
    st.session_state.setdefault(f"payment_{i}", float(defaults[f"PAY_AMT{i}"]))
    st.session_state.setdefault(f"status_{i}", defaults[column])

render_hero(bundle)
scenario_tab, finance_tab, validation_tab, guide_tab = st.tabs(
    ["Risk senaryosu", "Bütçe ve borç takibi", "Doğrulama sonuçları", "Modeli tanıyın"]
)

with scenario_tab:
    st.caption("01 / KEŞFEDİN · Tarihsel kredi kartı verisiyle bir model deneyi")
    main_column, side_column = st.columns([1.45, 1], gap="large")
    with side_column:
        result_slot = st.container(border=True, key="result_panel")
        with st.container(border=True, key="threshold_panel"):
            st.markdown("#### Karar sizin eşiğinizde")
            threshold = st.slider(
                "Sınıf 1 için olasılık eşiği",
                min_value=0.05, max_value=0.95,
                value=float(bundle["threshold"]), step=0.01, format="%.2f",
                key="risk_threshold",
                help="Olasılık bu değere eşit veya yüksekse sınıf 1 gösterilir.",
            )
            st.caption(
                "Eşik sınıfı değiştirir; modelin olasılığı aynı kalır. "
                "Daha düşük eşik, daha çok kaydı sınıf 1 olarak işaretler."
            )
            st.caption(
                "Başlangıç 0,20: doğrulamada denenen dört seçenekte F1'i en yüksek "
                "olan eşik. Gerçek bir kredi politikası değildir."
            )

    with main_column:
        with st.container(border=True, key="scenario_form_panel"):
            st.subheader("Bir senaryo, bir olasılık")
            st.caption("Bir örnekle başlayın ya da kendi sentetik girdilerinizi oluşturun.")
            median_button, delay_button = st.columns(2)
            median_button.button(
                "Medyan örnek", key="preset_median", width="stretch",
                on_click=fill_scenario, args=(False,),
            )
            delay_button.button(
                "İki ay gecikme", key="preset_delay", width="stretch",
                on_click=fill_scenario, args=(True,),
            )
            st.caption(
                "Örnekler gerçek kişi değildir. İkinci örnekte yalnız son iki ayın "
                "ödeme durumu 2 ay gecikme koduna alınır."
            )
            with st.form("risk_scenario", border=False):
                values = {}
                values["LIMIT_BAL"] = st.number_input(
                    "Kredi limiti · NTD", min_value=0.01,
                    value=None, step=1000.0, format="%.2f", key="limit_bal",
                )
                st.markdown("**Altı aylık kredi geçmişi**")
                month_names = [
                    "Eylül 2005", "Ağustos 2005", "Temmuz 2005",
                    "Haziran 2005", "Mayıs 2005", "Nisan 2005",
                ]
                month_tabs = st.tabs(["Eyl", "Ağu", "Tem", "Haz", "May", "Nis"])
                for i, (month_tab, month_name, pay_column) in enumerate(
                    zip(month_tabs, month_names, PAY_COLUMNS), start=1
                ):
                    with month_tab:
                        st.caption(month_name)
                        amount_column, payment_column = st.columns(2)
                        with amount_column:
                            values[f"BILL_AMT{i}"] = st.number_input(
                                "Ekstre tutarı · NTD", value=None,
                                step=100.0, format="%.2f", key=f"bill_{i}",
                                help="Negatif ekstre tutarları veri setinde de bulunur; kabul edilir.",
                            )
                        with payment_column:
                            values[f"PAY_AMT{i}"] = st.number_input(
                                "Kaydedilen ödeme · NTD", min_value=0.0, value=None,
                                step=100.0, format="%.2f", key=f"payment_{i}",
                            )
                        options = list(bundle["categories"][pay_column])
                        values[pay_column] = st.selectbox(
                            "Ödeme durumu", options=options, index=None,
                            format_func=status_label, key=f"status_{i}",
                        )
                st.caption(
                    "Tutarlar Yeni Tayvan dolarıdır (NTD). −2 ve 0 kodları kaynakta "
                    "tanımlanmadığı için ham kod olarak gösterilir."
                )
                submitted = st.form_submit_button(
                    "Riski hesapla", key="calculate_risk", type="primary", width="stretch",
                )
            if submitted:
                try:
                    st.session_state["last_scenario"] = {
                        "probability": predict_risk(bundle, values),
                        "values": dict(values), "source": "Formdan gönderilen senaryo",
                    }
                except Exception as exc:
                    st.error(f"Tahmin hesaplanamadı: {exc}")

    result = st.session_state.get("last_scenario")
    with result_slot:
        st.caption("TAHMİN PANELİ / SON HESAPLANAN SENARYO")
        if result is None:
            st.markdown("### Sayıların anlattığını görün.")
            st.write(
                "Bir örnek seçtiğinizde modelin olasılığı burada görünür. "
                "Ardından eşiği değiştirip aynı tahminin sınıfını karşılaştırın."
            )
            st.caption("19 girdi → Ön işleme → Lojistik regresyon → Olasılık")
        else:
            probability = result["probability"]
            prediction = int(probability >= threshold)
            st.metric("Tahmini temerrüt olasılığı", f"%{100 * probability:.1f}")
            render_risk_meter(probability, threshold)
            threshold_column, class_column = st.columns(2)
            threshold_column.metric("Seçili eşik", f"%{100 * threshold:.0f}")
            class_column.metric("Model sınıfı", str(prediction))
            st.markdown(
                "**Sınıf 1 · Temerrüt olarak işaretlendi.**" if prediction
                else "**Sınıf 0 · Temerrüt olarak işaretlenmedi.**"
            )
            st.caption(result.get("source", "Son gönderilen senaryo"))
            st.caption(
                "Eşik değişince aynı olasılık üzerinden sınıf güncellenir. Formdaki "
                "girdileri değiştirdiğinizde yeniden hesaplayın."
            )
            export_row = {
                **result["values"], "temerrut_olasiligi": probability,
                "karar_esigi": threshold, "model_sinifi": prediction, "birim": "NTD",
                "kapsam": "Eğitim senaryosu; kredi kararı değildir",
            }
            st.download_button(
                "Senaryo sonucunu indir · CSV",
                pd.DataFrame([export_row]).to_csv(index=False).encode("utf-8-sig"),
                file_name="kredi-riski-senaryosu.csv", mime="text/csv",
                key="download_scenario", on_click="ignore", width="stretch",
            )
        st.caption(
            "UCI · 2005 Tayvan verisi. Bu çıktı bir kredi onayı veya ret kararı değildir."
        )

    if result is not None:
        with st.expander("Bu sonuçta kullanılan girdiler ve altı aylık görünüm"):
            st.caption("Yalnız son hesaplanan senaryo · Nisan–Eylül 2005 · NTD")
            month_order = ["Nis", "May", "Haz", "Tem", "Ağu", "Eyl"]
            history = [
                {"Ay": month_order[6 - i], "Tür": kind, "Tutar": result["values"][f"{prefix}{i}"]}
                for i in range(6, 0, -1)
                for kind, prefix in [("Ekstre", "BILL_AMT"), ("Ödeme", "PAY_AMT")]
            ]
            st.vega_lite_chart(pd.DataFrame(history), {
                "mark": {"type": "line", "point": True, "strokeWidth": 2.5},
                "encoding": {
                    "x": {"field": "Ay", "type": "ordinal", "sort": month_order, "title": "2005"},
                    "y": {"field": "Tutar", "type": "quantitative", "title": "NTD"},
                    "color": {"field": "Tür", "type": "nominal", "scale": {"range": ["#147D75", "#B68543"]}},
                    "tooltip": [{"field": "Ay"}, {"field": "Tür"}, {"field": "Tutar", "format": ",.2f"}],
                },
                "height": 220,
                "config": {"background": "transparent", "view": {"stroke": None}},
            }, width="stretch")
            st.dataframe(pd.DataFrame({
                "Sütun": active_features,
                "Gönderilen değer": [result["values"][c] for c in active_features],
            }), hide_index=True, width="stretch")

with finance_tab:
    currency_choice = render_currency_controls()
    if currency_choice is not None:
        render_finance_demo(currency=currency_choice[0], try_per_unit=currency_choice[1])

with validation_tab:
    st.caption("03 / DEĞERLENDİRİN · Aynı model, dört karar eşiği")
    st.subheader("Her eşik bir tercih")
    st.write(
        "Kaç temerrüdü yakalıyoruz? Kaç yanlış alarm üretiyoruz? "
        "Doğruluğun tek başına anlatamadığı dengeyi inceleyin."
    )
    st.caption(
        f"{int(bundle['training_rows']):,} alt eğitim · "
        f"{int(bundle['validation_rows']):,} doğrulama kaydı. "
        "Bunlar bağımsız test sonuçları değildir."
    )
    render_threshold_comparison(bundle)
    validation_frame = pd.DataFrame(bundle["validation_thresholds"]).rename(columns={
        "Esik": "Eşik", "FN (kacan)": "FN · Kaçan temerrüt", "FP (yanlis alarm)": "FP · Yanlış alarm",
    })
    with st.expander("Dört eşiğin tüm ölçümlerini görün", expanded=False):
        st.dataframe(validation_frame.style.format({
            "Eşik": "{:.2f}", "Precision": "{:.3f}", "Recall": "{:.3f}", "F1": "{:.3f}",
        }), hide_index=True, width="stretch")
        st.caption("Colab'da kaydedilmiş değerlerdir; senaryo kaydırıcısı bu tabloyu değiştirmez.")
    with st.container(border=True, key="validation_panel"):
        metric_column, explanation_column = st.columns([1, 2])
        metric_column.metric("Doğrulama Brier skoru", f"{bundle['validation_brier']:.4f}")
        explanation_column.markdown("**Olasılıklar ne kadar isabetli?**")
        explanation_column.write(
            "Brier skoru olasılık tahminlerinin ortalama karesel hatasıdır; küçük değer "
            "daha iyidir. Beş gruplu kalibrasyon kontrolü, her kişi veya alt grup için "
            "kalibrasyon garantisi vermez."
        )
    st.caption(
        "0,20, denenen dört seçenekte en yüksek F1'i veren keşif amaçlı başlangıçtır. "
        "F1, yanlış alarm ve kaçırmanın parasal maliyetlerini ölçmez. Aynı doğrulama "
        "bölümünde yapılan bu seçim, yeni veride aynı başarıyı garanti etmez."
    )

with guide_tab:
    st.caption("04 / ANLAYIN · Veriden ekrana uzanan yolculuk")
    st.subheader("Kara kutu yerine açık adımlar")
    steps = [
        ("01", "Girdiler", "Limit ve altı aylık ödeme geçmişinden 19 aktif değişken."),
        ("02", "Ön işleme", "Eksik değer doldurma, ölçekleme ve kategorik kodlama."),
        ("03", "Olasılık", "Lojistik regresyonla sonraki ayın temerrüt sınıfı tahmini."),
        ("04", "Karar eşiği", "Olasılığın seçili eşiğe göre sınıf 0 veya 1 olması."),
    ]
    for column, (number, title, explanation) in zip(st.columns(4), steps):
        with column:
            with st.container(border=True):
                st.caption(number)
                st.markdown(f"**{title}**")
                st.write(explanation)
    st.markdown("#### İki deney, iki ayrı amaç")
    st.write(
        "**Risk senaryosu** Nisan–Eylül 2005 Tayvan kredi kartı verisiyle eğitilen "
        "modeli kullanır; para birimi NTD'dir. **Bütçe ve borç takibi** ise 12 aylık "
        "TL kayıtlarıyla çalışan, çeşitli para birimlerinde rapor sunan bir planlama aracıdır. Bütçe alanları mevcut modele "
        "ek girdi olarak verilmez ve makine öğrenmesiyle değerlendirilmez."
    )
    st.write(
        "**Model sınırları:** Sınıf 1 sonraki ay temerrüdü, sınıf 0 temerrüt olmamasını "
        "temsil eder. AGE, SEX, EDUCATION ve MARRIAGE mevcut modelde kullanılmaz. "
        "Bu, modelin adil olduğunu tek başına göstermez. Tarihsel performans güncel "
        "bankacılık kararları için uygunluk kanıtı değildir."
    )
    st.link_button(
        "Kaynak kodu ve proje notları ↗", "https://github.com/ataberkbora3426/banka-kredi-riski",
        width="stretch",
    )
    st.markdown(
        "[UCI veri kaynağı](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) "
        "· [scikit-learn kalibrasyon rehberi](https://scikit-learn.org/stable/modules/calibration.html)"
    )
    with st.expander("Modelin oluşturulduğu ortam"):
        st.json(bundle["versions"])

render_footer()

