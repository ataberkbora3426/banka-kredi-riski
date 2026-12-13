"""Sunum bileşenleri; modelin verilerini ve tahmin mantığını değiştirmez."""

from html import escape
import math
from textwrap import dedent

import streamlit as st

from risk_core import get_active_features


def _html(markup):
    st.markdown(dedent(markup).strip(), unsafe_allow_html=True)


def _integer(value):
    return f"{int(value):,}".replace(",", ".")


def _percent(value, decimals=0):
    return f"{100 * float(value):.{decimals}f}".replace(".", ",") + "%"


def apply_design():
    """Uygulamanın ortak görsel dilini uygular; yerel kontrolleri korur."""
    _html(
        """
        <style>
        :root {
          --kr-ink: #112d3b;
          --kr-muted: #65757b;
          --kr-teal: #117d73;
          --kr-mint: #c8f0dc;
          --kr-line: #dce4df;
          --kr-paper: #f5f6f2;
          --kr-coral: #b96b4d;
        }
        [data-testid="stMainBlockContainer"] {
          max-width: 1280px; padding-top: 4.8rem; padding-bottom: 2rem;
        }
        [data-testid="stMain"] { background: var(--kr-paper); }
        [data-testid="stForm"] {
          background: #fff; border: 1px solid var(--kr-line);
          border-radius: 20px; padding: 1.35rem;
          box-shadow: 0 3px 14px #173b2c03;
        }
        .st-key-scenario_form_panel, .st-key-result_panel, .st-key-validation_panel {
          border-radius: 20px; padding: 1.3rem; background: #fff;
        }
        .st-key-scenario_form_panel [data-testid="stForm"] {
          border: 0; border-radius: 0; padding: 0;
          background: transparent; box-shadow: none;
        }
        [data-testid="stMetric"] {
          background: #fff; border: 1px solid var(--kr-line);
          border-radius: 16px; padding: 1rem 1.15rem;
        }
        [data-testid="stMetricValue"] {
          color: var(--kr-ink); font-size: 1.9rem; letter-spacing: -.045em;
        }
        [data-testid="stTabs"] button[role="tab"] {
          font-weight: 600; padding: .7rem 1.15rem;
        }
        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
          color: var(--kr-teal);
        }
        [data-testid="stFormSubmitButton"] button {
          border-radius: 11px; min-height: 3rem; font-weight: 650;
        }
        .kr-masthead, .kr-hero, .kr-risk, .kr-chart, .kr-footer {
          color: var(--kr-ink);
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }
        .kr-masthead {
          display: flex; align-items: center; justify-content: space-between;
          gap: 1rem; margin-bottom: 1.25rem;
        }
        .kr-brand { display: flex; align-items: center; gap: .75rem; }
        .kr-brand-icon {
          width: 39px; height: 39px; display: grid; place-items: center;
          border-radius: 12px; background: var(--kr-ink); color: var(--kr-mint);
        }
        .kr-brand-name { font-size: 1.03rem; font-weight: 750; letter-spacing: -.035em; }
        .kr-brand-note { color: var(--kr-muted); font-size: .72rem; margin-top: .07rem; }
        .kr-top-link {
          color: var(--kr-muted) !important; font-size: .79rem;
          text-decoration: none !important; font-weight: 600;
        }
        .kr-top-link:hover { color: var(--kr-teal) !important; }
        .kr-hero {
          position: relative; overflow: hidden; background: #102b3a;
          color: #fff; border-radius: 26px; padding: 2rem 2.6rem 0;
          margin-bottom: 1.5rem;
        }
        .kr-hero::before {
          content: ""; position: absolute; pointer-events: none;
          width: 420px; height: 420px; right: -190px; top: -240px;
          border: 1px solid #a3dfcb1f; border-radius: 50%;
          box-shadow: 0 0 0 66px #a3dfcb05, 0 0 0 132px #a3dfcb04;
        }
        .kr-hero-main { display: grid; grid-template-columns: 1.35fr 1fr; gap: 3rem; }
        .kr-eyebrow {
          font-size: .68rem; font-weight: 750; letter-spacing: .17em;
          text-transform: uppercase; line-height: 1.5;
        }
        .kr-hero .kr-eyebrow { color: #aedfc8; }
        .kr-live-dot {
          display: inline-block; width: 6px; height: 6px; border-radius: 100%;
          background: #bdebd2; margin-right: .5rem; vertical-align: middle;
        }
        .kr-hero h1 {
          color: #fff; font-size: clamp(2.2rem, 4.3vw, 3.3rem);
          font-weight: 650; letter-spacing: -.06em; line-height: 1.09;
          padding: 0; margin: .7rem 0 .65rem;
        }
        .kr-hero h1 span { color: #c1edce; }
        .kr-hero-copy {
          font-size: .9rem; color: #bfd0d5; line-height: 1.6;
          max-width: 490px; margin: 0 0 1rem;
        }
        .kr-hero-tags { display: flex; flex-wrap: wrap; gap: .45rem; margin-bottom: 1.1rem; }
        .kr-hero-tag {
          border: 1px solid #a5c4c533; border-radius: 6px;
          padding: .35rem .55rem; font-size: .67rem; color: #d6e3e3;
        }
        .kr-flow { align-self: center; padding: .4rem 0 1.1rem; position: relative; }
        .kr-flow-label { color: #8faeb8; font-size: .65rem; letter-spacing: .15em; margin-bottom: .9rem; }
        .kr-flow-step {
          display: flex; gap: .9rem; align-items: center; padding: .75rem .9rem;
          border: 1px solid #9bbac129; border-radius: 12px; background: #173747;
        }
        .kr-flow-num { color: #9fbdc3; font-size: .67rem; font-variant-numeric: tabular-nums; }
        .kr-flow-text { flex: 1; font-size: .8rem; font-weight: 600; }
        .kr-flow-detail { display: block; font-size: .67rem; color: #a2bcc5; font-weight: 400; margin-top: .2rem; }
        .kr-flow-plus { color: #bfe8d2; font-size: 1rem; }
        .kr-flow-connector { height: 13px; border-left: 1px solid #799d9e66; margin-left: 1.25rem; }
        .kr-flow-step.kr-flow-final { background: #c7edda; border-color: #c7edda; color: #133c3e; }
        .kr-flow-final .kr-flow-num, .kr-flow-final .kr-flow-detail { color: #44776e; }
        .kr-flow-final .kr-flow-plus { color: #215950; }
        .kr-facts {
          display: grid; grid-template-columns: repeat(3, 1fr);
          margin-top: .6rem; border-top: 1px solid #83a8ae30;
        }
        .kr-fact { padding: .85rem 0 1rem; display: flex; align-items: baseline; gap: .65rem; }
        .kr-fact strong { color: #fff; font-size: 1.25rem; letter-spacing: -.035em; font-weight: 650; }
        .kr-fact span { color: #9fbbc4; font-size: .7rem; }
        .kr-section-tag { color: var(--kr-teal); font-size: .67rem; font-weight: 750; letter-spacing: .13em; text-transform: uppercase; margin-top: .8rem; }
        .kr-section-title { color: var(--kr-ink); font-size: 1.7rem; font-weight: 650; letter-spacing: -.045em; margin: .25rem 0 .4rem; line-height: 1.2; }
        .kr-section-copy { color: var(--kr-muted); font-size: .86rem; line-height: 1.6; margin: 0 0 1.2rem; max-width: 750px; }
        .kr-chart {
          border: 1px solid var(--kr-line); border-radius: 20px;
          background: #fff; padding: 1.5rem 1.7rem; margin: .3rem 0 1rem;
        }
        .kr-risk { margin: .05rem 0; padding: 0; }
        .kr-risk svg { display: block; width: 100%; height: auto; }
        .st-key-result_panel [data-testid="stMetric"] {
          border: 0; padding: 0; background: transparent;
        }
        .kr-chart-top { display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap; align-items: center; margin-bottom: .4rem; }
        .kr-chart h3 { font-size: 1.1rem; line-height: 1.3; letter-spacing: -.03em; padding: 0; margin: 0; font-weight: 650; }
        .kr-chart-legend { display: flex; flex-wrap: wrap; gap: 1rem; font-size: .68rem; color: var(--kr-muted); }
        .kr-swatch { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: .3rem; }
        .kr-chart svg { display: block; width: 100%; height: auto; }
        .kr-bars { margin-top: 1.2rem; }
        .kr-bar-row { display: grid; grid-template-columns: 68px 1fr; gap: 1rem; padding: .7rem .55rem; margin: .3rem -.55rem; border-radius: 10px; }
        .kr-bar-row-current { background: #f0f7f1; }
        .kr-bar-label { align-self: center; font-size: 1rem; font-weight: 650; }
        .kr-bar-pair { display: grid; gap: .55rem; }
        .kr-bar-observation { display: grid; grid-template-columns: 1fr 36px; align-items: center; gap: .65rem; }
        .kr-bar-track { height: 13px; background: #edf1ec; border-radius: 4px; }
        .kr-bar-fill { height: 13px; border-radius: 4px; }
        .kr-bar-count { color: #24424d; font-size: .78rem; font-weight: 650; font-variant-numeric: tabular-nums; }
        .kr-bar-axis { display: flex; justify-content: space-between; margin: .9rem 3.2rem 0 5.25rem; font-size: .65rem; color: #71838a; }
        .st-key-threshold_panel { background: #edf2eb; border: 1px solid #dce5da; border-radius: 18px; padding: 1.2rem; }
        .kr-chart-note { font-size: .73rem; color: var(--kr-muted); line-height: 1.6; margin-top: .2rem; }
        .kr-footer {
          border-top: 1px solid var(--kr-line); padding-top: 1.4rem; margin-top: 2rem;
          display: flex; justify-content: space-between; gap: 1rem;
        }
        .kr-footer-name { font-size: .8rem; font-weight: 650; margin-bottom: .3rem; }
        .kr-footer-note { color: var(--kr-muted); font-size: .7rem; line-height: 1.7; max-width: 720px; }
        .kr-footer-link { color: var(--kr-teal) !important; white-space: nowrap; font-size: .73rem; text-decoration: none !important; }
        .st-key-finance_overview [data-testid="stMetricValue"] { font-size: 1.4rem; }
        .st-key-finance_overview [data-testid="stMetricValue"] > div {
          white-space: normal; overflow-wrap: anywhere; font-variant-numeric: tabular-nums;
        }
        @media (max-width: 1000px) {
          .st-key-finance_overview [data-testid="stHorizontalBlock"] {
            display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .75rem;
          }
          .st-key-finance_overview [data-testid="stColumn"] { min-width: 0; width: 100% !important; }
          .st-key-finance_overview [data-testid="stMetric"] { padding: .8rem; }
          .st-key-finance_overview [data-testid="stMetricValue"] { font-size: 1.1rem; }
        }
        @media (max-width: 760px) {
          [data-testid="stMainBlockContainer"] { padding-top: 4.5rem; }
          .kr-hero { padding: 1.8rem 1.5rem 0; border-radius: 20px; }
          .kr-hero-main { grid-template-columns: 1fr; gap: .25rem; }
          .kr-hero h1 { font-size: 2.8rem; }
          .kr-hero-copy { font-size: .88rem; }
          .kr-hero-tags { margin-bottom: 1.2rem; }
          .kr-flow { display: none; }
          .kr-fact { display: block; padding: 1rem 0; }
          .kr-fact strong { display: block; font-size: 1.2rem; }
          .kr-fact span { font-size: .62rem; }
          .kr-chart { padding: 1.15rem 1rem; border-radius: 16px; }
          .st-key-scenario_form_panel, .st-key-result_panel, .st-key-validation_panel { padding: 1rem; border-radius: 16px; }
          .kr-footer { flex-direction: column; }
          .kr-top-link { font-size: .7rem; }
          .kr-brand-name { font-size: .93rem; }
          .kr-bar-row { grid-template-columns: 47px 1fr; gap: .6rem; }
          .kr-bar-axis { margin-left: 3.5rem; }
        }
        @media (prefers-reduced-motion: no-preference) {
          .kr-hero { animation: kr-appear .45s ease-out both; }
          @keyframes kr-appear { from { opacity: .4; transform: translateY(5px); } to { opacity: 1; transform: translateY(0); } }
        }
        </style>
        """
    )


def render_hero(bundle):
    """Gerçek eğitim/doğrulama boyutlarıyla üst tanıtım alanını gösterir."""
    training_rows = _integer(bundle["training_rows"])
    validation_rows = _integer(bundle["validation_rows"])
    feature_count = len(get_active_features(bundle))
    _html(
        f"""
        <div class="kr-masthead">
          <div class="kr-brand">
            <div class="kr-brand-icon" aria-hidden="true">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none"><path d="M5 18V13M12 18V8M19 18V4" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
            </div>
            <div><div class="kr-brand-name">Kredi Riski Atölyesi</div><div class="kr-brand-note">Ata Berk Bora · Makine öğrenmesi portföyü</div></div>
          </div>
          <a class="kr-top-link" href="https://github.com/ataberkbora3426/banka-kredi-riski" target="_blank" rel="noopener noreferrer">GitHub'da incele ↗</a>
        </div>
        <section class="kr-hero" aria-label="Proje tanıtımı">
          <div class="kr-hero-main">
            <div>
              <div class="kr-eyebrow"><span class="kr-live-dot" aria-hidden="true"></span>Veri bilimi · Etkileşimli eğitim demosu</div>
              <h1>Veriden,<br><span>görünür riske.</span></h1>
              <p class="kr-hero-copy">Kredi geçmişinden model olasılığına: eşiği keşfedin. Ayrı bütçe demosunda gelir, borç ve vadeleri takip edin.</p>
              <div class="kr-hero-tags"><span class="kr-hero-tag">Lojistik regresyon</span><span class="kr-hero-tag">Eşik analizi</span><span class="kr-hero-tag">Bütçe ve vade takibi</span></div>
            </div>
            <div class="kr-flow" aria-label="Tahmin akışı">
              <div class="kr-flow-label">BİR SENARYO, ÜÇ ADIM</div>
              <div class="kr-flow-step"><span class="kr-flow-num">01</span><div class="kr-flow-text">Kredi geçmişi<span class="kr-flow-detail">Limit, ekstreler ve ödeme davranışı</span></div><span class="kr-flow-plus" aria-hidden="true">↗</span></div>
              <div class="kr-flow-connector" aria-hidden="true"></div>
              <div class="kr-flow-step"><span class="kr-flow-num">02</span><div class="kr-flow-text">Lojistik regresyon<span class="kr-flow-detail">Ön işleme ve tahmin tek Pipeline'da</span></div><span class="kr-flow-plus" aria-hidden="true">↗</span></div>
              <div class="kr-flow-connector" aria-hidden="true"></div>
              <div class="kr-flow-step kr-flow-final"><span class="kr-flow-num">03</span><div class="kr-flow-text">Olasılık + karar eşiği<span class="kr-flow-detail">Tahmini okuyun, sınıfın nasıl değiştiğini görün</span></div><span class="kr-flow-plus" aria-hidden="true">↗</span></div>
            </div>
          </div>
          <div class="kr-facts" aria-label="Bu uygulamadaki modelin kapsamı">
            <div class="kr-fact"><strong>{feature_count}</strong><span>aktif girdi</span></div>
            <div class="kr-fact"><strong>{training_rows}</strong><span>alt eğitim kaydı</span></div>
            <div class="kr-fact"><strong>{validation_rows}</strong><span>doğrulama kaydı</span></div>
          </div>
        </section>
        """
    )


def render_risk_meter(probability, threshold):
    """0–100% ekseninde tahmin ve eşiği gösterir; risk bandı üretmez."""
    probability, threshold = float(probability), float(threshold)
    if not all(math.isfinite(x) and 0 <= x <= 1 for x in (probability, threshold)):
        raise ValueError("Olasılık ve eşik 0 ile 1 arasında sonlu sayılar olmalıdır.")
    prediction = int(probability >= threshold)
    probability_label = _percent(probability, 1)
    threshold_label = _percent(threshold)
    start, length = 14, 372
    point_x = start + length * probability
    threshold_x = start + length * threshold
    # Uçtaki etiketler SVG sınırının içinde kalır; işaretler gerçek konumdadır.
    threshold_label_x = min(330, max(70, threshold_x))
    class_text = "Temerrüt olarak işaretlendi" if prediction else "Temerrüt olarak işaretlenmedi"
    description = escape(
        f"Tahmini temerrüt olasılığı {probability_label}; seçili eşik {threshold_label}. "
        f"Model sınıfı {prediction}: {class_text.lower()}."
    )
    ticks = "".join(
        f'<text x="{start + length * fraction:.1f}" y="99" text-anchor="{anchor}" fill="#73848a" font-size="11">{label}</text>'
        for fraction, label, anchor in ((0, "0%", "start"), (.25, "25%", "middle"), (.5, "50%", "middle"), (.75, "75%", "middle"), (1, "100%", "end"))
    )
    _html(
        f"""
        <div class="kr-risk">
          <svg viewBox="0 0 400 112" role="img" aria-label="{description}">
            <title>{description}</title>
            <rect x="14" y="53" width="372" height="12" rx="6" fill="#e9efeb"/>
            <rect x="14" y="53" width="{length * probability:.3f}" height="12" rx="6" fill="#117d73"/>
            <line x1="{threshold_x:.3f}" y1="35" x2="{threshold_x:.3f}" y2="79" stroke="#7c8f99" stroke-width="1.5" stroke-dasharray="3 3"/>
            <text x="{threshold_label_x:.3f}" y="21" text-anchor="middle" fill="#506771" font-size="12" font-weight="600">Eşik · {threshold_label}</text>
            <circle cx="{point_x:.3f}" cy="59" r="8" fill="#117d73" stroke="#fff" stroke-width="3"/>
            {ticks}
          </svg>
        </div>
        """
    )


def render_threshold_comparison(bundle):
    """Kaydedilmiş dört doğrulama eşiğinin FN/FP sayılarını karşılaştırır."""
    rows = list(bundle["validation_thresholds"])
    if len(rows) != 4:
        raise ValueError("Bu karşılaştırma kaydedilmiş dört eşik sonucu için hazırlanmıştır.")
    observations = [
        (float(row["Esik"]), int(row["FN (kacan)"]), int(row["FP (yanlis alarm)"]))
        for row in rows
    ]
    axis_max = max(100, math.ceil(max(max(fn, fp) for _, fn, fp in observations) / 100) * 100)
    body = []
    for threshold, fn, fp in observations:
        current_class = " kr-bar-row-current" if math.isclose(threshold, float(bundle["threshold"])) else ""
        body.append(f'<div class="kr-bar-row{current_class}"><div class="kr-bar-label">{_percent(threshold)}</div><div class="kr-bar-pair">')
        for value, label, color in ((fn, "FN · Kaçan temerrüt", "#b96b4d"), (fp, "FP · Yanlış alarm", "#117d73")):
            width = 100 * value / axis_max
            body.append(f'<div class="kr-bar-observation" aria-label="{label}: {_integer(value)} kayıt"><div class="kr-bar-track" aria-hidden="true"><div class="kr-bar-fill" style="width:{width:.3f}%;background:{color}"></div></div><span class="kr-bar-count">{_integer(value)}</span></div>')
        body.append('</div></div>')
    description = "Dört doğrulama eşiğinde kaçan temerrüt ve yanlış alarm sayıları. " + "; ".join(
        f"Eşik {_percent(threshold)}: FN {fn}, FP {fp}" for threshold, fn, fp in observations
    )
    _html(
        f"""
        <section class="kr-chart" aria-label="Karar eşiği karşılaştırması">
          <div class="kr-chart-top"><h3>Eşik değişince ne olur?</h3><div class="kr-chart-legend"><span><i class="kr-swatch" style="background:#b96b4d" aria-hidden="true"></i>FN · Kaçan temerrüt</span><span><i class="kr-swatch" style="background:#117d73" aria-hidden="true"></i>FP · Yanlış alarm</span></div></div>
          <div class="kr-bars" role="img" aria-label="{escape(description)}">{''.join(body)}<div class="kr-bar-axis" aria-hidden="true"><span>0</span><span>{_integer(axis_max)} kayıt</span></div></div>
          <div class="kr-chart-note">Aynı {_integer(bundle['validation_rows'])} doğrulama kaydında ölçülen dört seçenek. Renkli zemin, uygulamanın başlangıç eşiğini gösterir. Senaryo eşiği değiştiğinde bu kaydedilmiş sonuçlar değişmez.</div>
        </section>
        """
    )


def render_footer():
    """Kaynak, yazar ve tarihsel kapsamı kısa biçimde belirtir."""
    _html(
        """
        <footer class="kr-footer">
          <div><div class="kr-footer-name">Ata Berk Bora · Kredi Riski Atölyesi</div><div class="kr-footer-note">Risk modeli: UCI Default of Credit Card Clients · Tayvan, 2005 · NTD.<br>Bütçe demosu: TL kayıtlar · çoklu para birimi raporları · yalnız oturumluk örnekler.<br>Eğitim ve portföy demosu. Modelin güncel bankacılık kararlarında kullanılabilirliği gösterilmemiştir.</div></div>
          <a class="kr-footer-link" href="https://github.com/ataberkbora3426/banka-kredi-riski" target="_blank" rel="noopener noreferrer">Kod ve yöntem ↗</a>
        </footer>
        """
    )
