"""Para birimi dönüşümü ve harici kaynaktan gelen kurun doğrulanması."""

from datetime import date
from decimal import Decimal
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from currency_utils import convert_cents, format_money, parse_tcmb_quote


class CurrencyTests(unittest.TestCase):
    def test_conversion_preserves_tl_and_converts_signed_values_with_rounding(self):
        self.assertEqual(convert_cents(123456), 1234.56)
        self.assertEqual(convert_cents(123456, "USD", 40), 30.86)
        self.assertEqual(convert_cents(-10000, "USD", 40), -2.50)
        self.assertEqual(format_money(123456), "1.234,56 TL")
        self.assertEqual(format_money(123456, "USD", 40), "30,86 USD")

    def test_usd_requires_valid_rate(self):
        for rate in (None, 0, -1, "nan", "inf", "abc"):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                convert_cents(10000, "USD", rate)
        with self.assertRaises(ValueError):
            convert_cents(10000, "BTC", 40)

    def test_quote_uses_usd_selling_date_and_unit(self):
        payload = b'''<Tarih_Date Tarih="11.12.2026"><Currency Kod="EUR"><Unit>1</Unit><ForexSelling>50</ForexSelling></Currency><Currency Kod="USD"><Unit>1</Unit><ForexBuying>39.5</ForexBuying><ForexSelling>40.25</ForexSelling></Currency></Tarih_Date>'''
        quote = parse_tcmb_quote(payload)
        self.assertEqual(quote.try_per_unit, Decimal("40.25"))
        self.assertEqual(quote.published_on, date(2026, 12, 11))

    def test_invalid_or_missing_quote_is_rejected(self):
        for payload in (b"<html>unavailable</html>", b"<broken", b'<Tarih_Date Tarih="11.12.2026"><Currency Kod="USD"><Unit>1</Unit><ForexSelling>0</ForexSelling></Currency></Tarih_Date>'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                parse_tcmb_quote(payload)

    def test_multi_currency_quotes_normalize_yen_unit_and_keep_currency_identity(self):
        payload = b'<Tarih_Date Tarih="11.12.2026"><Currency Kod="EUR"><Unit>1</Unit><ForexSelling>50</ForexSelling></Currency><Currency Kod="JPY"><Unit>100</Unit><ForexSelling>25</ForexSelling></Currency></Tarih_Date>'
        euro = parse_tcmb_quote(payload, "EUR")
        yen = parse_tcmb_quote(payload, "JPY")
        self.assertEqual(euro.currency, "EUR")
        self.assertEqual(yen.currency, "JPY")
        self.assertEqual(yen.try_per_unit, Decimal("0.25"))
        self.assertEqual(convert_cents(10000, "JPY", yen.try_per_unit), 400.0)
        self.assertEqual(format_money(10000, "EUR", euro.try_per_unit), "2,00 EUR")
        with self.assertRaises(ValueError):
            parse_tcmb_quote(payload, "GBP")


if __name__ == "__main__":
    unittest.main()
