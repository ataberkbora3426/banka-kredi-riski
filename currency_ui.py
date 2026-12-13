"""Kamuya açık referans kuru veya kullanıcının senaryo kurunu seçer."""

from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from currency_utils import CURRENCY_NAMES, fetch_tcmb_quote


@st.cache_data(ttl=3600, show_spinner=False)
def _reference_quote(currency):
    # Yalnız kamuya açık kur bilgisi önbelleğe alınır; kullanıcı bütçeleri alınmaz.
    return fetch_tcmb_quote(currency)


def render_currency_controls():
    """Geçerli seçimde (birim, bir birimin TL karşılığı), eksik kurda None verir."""
    with st.container(border=True, key="currency_controls"):
        currency = st.selectbox(
            "Rapor para birimi", options=list(CURRENCY_NAMES),
            format_func=lambda code: f"{code} · {CURRENCY_NAMES[code]}",
            key="currency_display",
        )
        if currency == "TRY":
            st.caption("Kayıt birimi TL. Başka para birimi seçerseniz raporlar kurla dönüştürülür; kayıtlar aynı kalır.")
            return "TRY", None

        source = st.radio(
            "Dönüşüm kuru", ["TCMB referansı", "Kendi senaryo kurum"],
            horizontal=True, key="currency_rate_source",
        )
        if source == "TCMB referansı":
            try:
                with st.spinner(f"{currency} referans kuru alınıyor…"):
                    quote = _reference_quote(currency)
                today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
                if quote.published_on > today:
                    raise ValueError("Kur tarihi gelecekte.")
                rate = float(quote.try_per_unit)
                st.caption(
                    f"1 {currency} = {rate:.6f} TL · TCMB döviz satış referansı · "
                    f"Yayın tarihi: {quote.published_on:%d.%m.%Y}. Anlık işlem kuru değildir."
                )
                if (today - quote.published_on).days > 7:
                    st.warning("Bu kurun yayın tarihi yedi günden eski. İsterseniz kendi senaryo kurunuzu girin.")
                st.caption("Seçilen tek kur bütün aylara görüntüleme için uygulanır; aylara ait tarihsel kur değildir.")
                st.markdown("[TCMB kur kaynağı](https://www.tcmb.gov.tr/kurlar/today.xml)")
                return currency, rate
            except Exception:
                st.info(f"TCMB kuru şu anda alınamıyor. {currency} görünümü için aşağıya kendi senaryo kurunuzu girin.")

        rate = st.number_input(
            f"1 {currency} kaç TL? · Senaryo kuru", min_value=0.000001, max_value=1_000_000.0,
            value=None, step=0.01, format="%.6f", key=f"currency_manual_rate_{currency}",
            placeholder="Kendi karşılaştırma kurunuz",
        )
        st.caption("Bu, sizin girdiğiniz senaryo kurudur; canlı kur olduğu iddia edilmez. Bütün aylara aynı kur uygulanır.")
        if rate is None:
            st.info("Raporları görmek için bir kur girin veya TL görünümüne dönün.")
            return None
        return currency, float(rate)

