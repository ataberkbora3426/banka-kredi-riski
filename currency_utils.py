"""TL kayıtlarını farklı para birimlerinde raporlama ve TCMB referans kuru okuma."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from urllib.request import Request, urlopen
from xml.etree import ElementTree


TCMB_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"
CURRENCY_NAMES = {
    "TRY": "Türk lirası", "USD": "ABD doları", "EUR": "Euro",
    "GBP": "İngiliz sterlini", "CHF": "İsviçre frangı",
    "CAD": "Kanada doları", "AUD": "Avustralya doları", "JPY": "Japon yeni",
}


@dataclass(frozen=True)
class FxQuote:
    try_per_unit: Decimal
    published_on: date
    currency: str


def _rate(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Geçerli bir TL karşılık kuru girin.") from None
    if not result.is_finite() or result <= 0:
        raise ValueError("Kur sıfırdan büyük, sonlu bir sayı olmalı.")
    return result


def convert_cents(cents, currency="TRY", try_per_unit=None):
    """İşaretli TL kuruş tutarını seçili birime çevirir; kayıtları değiştirmez."""
    if not isinstance(cents, int) or isinstance(cents, bool):
        raise ValueError("Tutar tam sayı kuruş olmalı.")
    if currency not in CURRENCY_NAMES:
        raise ValueError("Desteklenmeyen para birimi.")
    value = Decimal(cents) / 100
    if currency != "TRY":
        value /= _rate(try_per_unit)
    return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def format_money(cents, currency="TRY", try_per_unit=None):
    value = convert_cents(cents, currency, try_per_unit)
    text = f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{text} {'TL' if currency == 'TRY' else currency}"


def parse_tcmb_quote(payload, currency="USD"):
    """Tarihli döviz satış değerini BİR birime indirger; hatalı veriyi reddeder."""
    if currency not in CURRENCY_NAMES or currency == "TRY":
        raise ValueError("Kur kaynağı için desteklenen bir yabancı para seçin.")
    try:
        root = ElementTree.fromstring(payload)
        published = datetime.strptime(root.attrib["Tarih"], "%d.%m.%Y").date()
        selected = next(node for node in root.findall("Currency") if node.get("Kod") == currency)
        selling = _rate(selected.findtext("ForexSelling"))
        unit = _rate(selected.findtext("Unit"))
        return FxQuote(selling / unit, published, currency)
    except (ElementTree.ParseError, KeyError, StopIteration, ValueError, TypeError):
        raise ValueError(f"TCMB yanıtında geçerli tarihli {currency} satış kuru bulunamadı.") from None


def fetch_tcmb_quote(currency="USD"):
    """Yalnız kamuya açık TCMB verisini ister; kişisel kayıt göndermez."""
    request = Request(TCMB_URL, headers={"User-Agent": "KrediRiskiAtolyesi/1.0"})
    with urlopen(request, timeout=6) as response:
        payload = response.read(1_000_001)
    if len(payload) > 1_000_000:
        raise ValueError("TCMB yanıtı beklenenden büyük.")
    return parse_tcmb_quote(payload, currency)
