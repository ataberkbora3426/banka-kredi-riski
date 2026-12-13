"""UCI kredi kartı verisiyle hazırlanmış eğitim amaçlı Streamlit demosu."""

from pathlib import Path

import pandas as pd
import streamlit as st

from risk_core import (
    MODEL_FILENAME,
    PAY_COLUMNS,
    get_active_features,
    load_bundle,
    predict_risk,
)


st.set_page_config(
    page_title="Kredi Riski Atölyesi",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
      .block-container { max-width: 1140px; padding-top: 2.3rem; }
      [data-testid="stMetricValue"] { font-size: 2rem; }
      div[data-testid="stForm"] { border-radius: 14px; }
      .eyebrow { color: #147d75; font-size: .82rem; font-weight: 700;
                 letter-spacing: .1em; text-transform: uppercase; margin-bottom: .5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def read_model(path, modified_time):
    # modified_time, dosya değiştirildiğinde önbelleğin yenilenmesini sağlar.
    return load_bundle(path)


def money_default(bundle, column):
    return float(bundle["defaults"][column])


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
    # Medyan iki kategori arasında kalırsa, var olan en yakın kategoriyi göster.
    return min(range(len(options)), key=lambda i: abs(float(options[i]) - value))


st.markdown('<div class="eyebrow">Makine öğrenmesi portföy projesi</div>', unsafe_allow_html=True)
st.title("Kredi Riski Atölyesi")
st.write(
    "Bir kredi kartı senaryosu oluşturun, lojistik regresyon modelinin tahminini "
    "inceleyin ve karar eşiğinin sınıflandırmayı nasıl değiştirdiğini görün."
)
st.info(
    "Eğitim demosu · UCI'nin 2005 dönemi Tayvan kredi kartı verileri kullanılmıştır. "
    "Tutarlar Yeni Tayvan Doları (NTD) cinsindedir. Bu modelin güncel bankacılık "
    "kararlarında kullanılabilirliği gösterilmemiştir."
)

model_path = Path(__file__).resolve().parent / MODEL_FILENAME
try:
    bundle = read_model(str(model_path), model_path.stat().st_mtime_ns)
    active_features = get_active_features(bundle)
except FileNotFoundError:
    st.error(f"Model dosyası bulunamadı: {MODEL_FILENAME}")
    st.write("Colab'dan indirdiğiniz bu dosyayı app.py ile aynı klasöre ekleyip uygulamayı yeniden başlatın.")
    st.stop()
except Exception as exc:
    st.error("Model dosyası açılamadı.")
    st.write("README'deki ortam kurulumunu ve modelin yanındaki dosya adını kontrol edin.")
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
    st.write("Farklı bir model paketi yerine bu projeyle birlikte verilen paketi kullanın.")
    st.stop()

scenario_tab, validation_tab, guide_tab = st.tabs(
    ["Risk senaryosu", "Doğrulama sonuçları", "Modeli tanıyın"]
)

with scenario_tab:
    main_column, side_column = st.columns([2.1, 1], gap="large")
    with side_column:
        st.subheader("Karar eşiği")
        threshold = st.slider(
            "Sınıf 1 için olasılık eşiği",
            min_value=0.05,
            max_value=0.95,
            value=float(bundle["threshold"]),
            step=0.01,
            format="%.2f",
            help="Modelin olasılığı bu değere eşit veya yüksekse sınıf 1 olarak işaretlenir.",
        )
        st.caption(
            "Başlangıç eşiği 0,20; doğrulamada denenen dört seçenek arasında en yüksek "
            "F1'i verdi. Slider, tek senaryonun sınıfını değiştirir."
        )
        st.write(
            "**Daha düşük eşik:** Daha çok kayıt sınıf 1 olur. Doğrulama verisinde "
            "kaçan temerrütler azalırken yanlış alarmlar artabilir."
        )

    with main_column:
        st.subheader("Bir senaryo oluşturun")
        st.caption(
            "Başlangıç tutarları alt eğitim verisinin medyanlarıdır; gerçek bir kişiyi "
            "temsil etmez. Aylık durumlar model paketindeki kategorilerden seçilir."
        )
        with st.form("risk_scenario"):
            values = {}
            values["LIMIT_BAL"] = st.number_input(
                "Kredi limiti · NTD",
                min_value=0.01,
                value=max(0.01, money_default(bundle, "LIMIT_BAL")),
                step=1000.0,
                format="%.2f",
            )
            st.write("**Altı aylık kredi geçmişi**")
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
                            "Ekstre tutarı · NTD",
                            value=money_default(bundle, f"BILL_AMT{i}"),
                            step=100.0,
                            format="%.2f",
                            key=f"bill_{i}",
                            help="Veri setinde negatif ekstre tutarları da vardır; bu alan negatif değer kabul eder.",
                        )
                    with payment_column:
                        values[f"PAY_AMT{i}"] = st.number_input(
                            "Kaydedilen ödeme · NTD",
                            min_value=0.0,
                            value=max(0.0, money_default(bundle, f"PAY_AMT{i}")),
                            step=100.0,
                            format="%.2f",
                            key=f"payment_{i}",
                        )
                    options = list(bundle["categories"][pay_column])
                    values[pay_column] = st.selectbox(
                        "Ödeme durumu",
                        options=options,
                        index=category_default(bundle, pay_column, options),
                        format_func=status_label,
                        key=f"status_{i}",
                    )
            st.caption(
                "−2 ve 0 kodlarının anlamı kaynak veri sözlüğünde açıklanmadığından "
                "bu kodlar olduğu gibi gösterilir."
            )
            submitted = st.form_submit_button("Riski hesapla", type="primary", width="stretch")

        if submitted:
            try:
                probability = predict_risk(bundle, values)
                st.session_state["last_scenario"] = {
                    "probability": probability,
                    "values": dict(values),
                }
            except Exception as exc:
                st.error(f"Tahmin hesaplanamadı: {exc}")

    st.divider()
    result = st.session_state.get("last_scenario")
    if result is None:
        st.caption("Sonucu görmek için senaryonuzu gönderip Riski hesapla düğmesine basın.")
    else:
        probability = result["probability"]
        prediction = int(probability >= threshold)
        st.subheader("Son gönderilen senaryonun sonucu")
        probability_column, threshold_column, class_column = st.columns([1, 1, 1.35])
        probability_column.metric("Tahmini temerrüt olasılığı", f"%{100 * probability:.1f}")
        threshold_column.metric("Seçili eşik", f"%{100 * threshold:.0f}")
        class_column.metric("Model sınıfı", str(prediction))
        st.write(
            "**Sınıf 1 · Temerrüt olarak işaretlendi.**"
            if prediction else "**Sınıf 0 · Temerrüt olarak işaretlenmedi.**"
        )
        st.caption(
            "Sonuç, son Hesapla işleminde gönderdiğiniz girdilere aittir. Eşik değişirse "
            "aynı olasılık üzerinden sınıf güncellenir. Girdileri değiştirince yeniden "
            "Riski hesapla düğmesine basın. Bu çıktı bir kredi onayı veya ret kararı değildir."
        )
        with st.expander("Bu sonuçta kullanılan girdiler"):
            input_table = pd.DataFrame(
                {"Sütun": active_features,
                 "Gönderilen değer": [result["values"][c] for c in active_features]}
            )
            st.dataframe(input_table, hide_index=True, width="stretch")

with validation_tab:
    st.subheader("Kaydedilen doğrulama sonuçları")
    st.write(
        f"Bu ekrandaki Pipeline **{int(bundle['training_rows']):,} kayıtla eğitildi**. "
        "Aşağıdaki eşikler ve kalibrasyon kontrolü, ayrı tutulan "
        f"**{int(bundle['validation_rows']):,} doğrulama kaydında** incelendi. "
        "Bu sayılar bağımsız test performansı olarak sunulmaz."
    )
    st.caption(
        "Tablo Colab'da kaydedilmiştir; senaryo slider'ını oynatınca değişmez. "
        "Her satır aynı doğrulama verisinde ölçülmüş bir eşiği gösterir."
    )
    validation_frame = pd.DataFrame(bundle["validation_thresholds"]).rename(
        columns={
            "Esik": "Eşik", "FN (kacan)": "FN · Kaçan temerrüt",
            "FP (yanlis alarm)": "FP · Yanlış alarm",
        }
    )
    st.dataframe(
        validation_frame.style.format(
            {"Eşik": "{:.2f}", "Precision": "{:.3f}",
             "Recall": "{:.3f}", "F1": "{:.3f}"}
        ),
        hide_index=True,
        width="stretch",
    )
    metric_column, explanation_column = st.columns([1, 2])
    metric_column.metric("Doğrulama Brier skoru", f"{bundle['validation_brier']:.4f}")
    explanation_column.write(
        "Brier skoru, olasılık tahminlerinin ortalama karesel hatasıdır; küçük değer "
        "daha iyidir. Colab'da 5 gruplu kalibrasyon grafiği de incelendi. Bu kaba "
        "kontrol, her kişi veya alt grup için kalibrasyon garantisi vermez."
    )
    st.write(
        "**Eşik seçimi:** 0,20, denenen 0,50 / 0,40 / 0,30 / 0,20 seçenekleri arasında "
        "F1'i en yüksek olan keşif amaçlı başlangıçtır. F1, yanlış alarm ve kaçırma "
        "maliyetlerini doğrudan ölçmez; doğrulamada yapılan seçim yeni veride aynı "
        "sonucu garanti etmez."
    )

with guide_tab:
    st.subheader("Bu demo nasıl çalışıyor?")
    st.markdown(
        "1. **Girdi:** Limit, altı ekstre tutarı, altı ödeme tutarı ve altı ödeme durumu.\n"
        "2. **Ön işleme:** Sayısal alanlarda medyanla eksik doldurma ve ölçekleme; "
        "ödeme durumlarında en sık değerle doldurma ve one-hot kodlama.\n"
        "3. **Model:** Lojistik regresyon, sınıf 1 için bir olasılık tahmini üretir.\n"
        "4. **Eşik:** Olasılık seçili eşiğe eşit veya yüksekse sınıf 1 gösterilir."
    )
    st.write(
        "Model, limit ve ödeme geçmişine ait 19 değişkeni kullanır. AGE, SEX, "
        "EDUCATION ve MARRIAGE bu modelin girdileri arasında kullanılmaz."
    )
    st.write(
        "**Sınıf 1:** Sonraki ay temerrüt. **Sınıf 0:** Sonraki ay temerrüt yok. "
        "Tahminler tarihsel veri örüntülerine dayanır. Demografik alanları "
        "kullanmamak tek başına adil tahmin garantisi sağlamaz."
    )
    st.markdown(
        "[UCI veri kaynağı](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) "
        "· [scikit-learn kalibrasyon rehberi](https://scikit-learn.org/stable/modules/calibration.html)"
    )
    with st.expander("Colab'da kaydedilen sürümler"):
        st.json(bundle["versions"])

st.divider()
st.caption("Kredi Riski Atölyesi · Açıklanabilir adımlarla hazırlanmış eğitim ve portföy demosu")
