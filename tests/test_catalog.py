import unittest
from decimal import Decimal

from catalog_cleaner import (build_catalog, clean_text, detect_columns, normalize,
                             parse_price, to_rows, whatsapp_text)


class TestPrices(unittest.TestCase):
    def test_arabic_digits_with_currency(self):
        self.assertEqual(parse_price("١٬٢٥٠٫٥٠ ج.م"), (Decimal("1250.50"), "EGP"))

    def test_word_currency(self):
        self.assertEqual(parse_price("240 جنيه"), (Decimal("240.00"), "EGP"))

    def test_plain_number(self):
        self.assertEqual(parse_price("320"), (Decimal("320.00"), None))

    def test_saudi_riyal(self):
        self.assertEqual(parse_price("99.99 ر.س"), (Decimal("99.99"), "SAR"))

    def test_empty_price(self):
        self.assertEqual(parse_price(""), (None, None))

    def test_free(self):
        self.assertEqual(parse_price("مجانا"), (None, None))

    def test_unreadable(self):
        self.assertEqual(parse_price("عند الطلب"), (None, None))


class TestColumns(unittest.TestCase):
    def test_arabic_headers(self):
        mapping = detect_columns(["اسم المنتج", "السعر", "الوصف", "الكمية", "الحالة"])
        self.assertEqual(mapping["title"], 0)
        self.assertEqual(mapping["price"], 1)
        self.assertEqual(mapping["description"], 2)
        self.assertEqual(mapping["quantity"], 3)

    def test_english_headers(self):
        mapping = detect_columns(["name", "price", "stock", "image"])
        self.assertEqual(mapping["title"], 0)
        self.assertEqual(mapping["price"], 1)
        self.assertEqual(mapping["quantity"], 2)

    def test_missing_title(self):
        report = build_catalog([["10", "وصف"]], ["السعر", "الوصف"])
        self.assertFalse(report.ok)


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.header = ["اسم المنتج", "السعر", "الوصف", "الكمية", "الحالة", "الصورة", "الماركة"]
        self.rows = [
            ["شامبو زيت الأرغان ٤٠٠ مل", "١٬٢٥٠ ج.م", "شامبو لطيف", "40", "متوفر", "a.jpg", "جمالك"],
            ["بلسم للشعر التالف", "240 جنيه", "بلسم", "25", "متوفر", "b.jpg", "جمالك"],
            ["سيرم فيتامين سي", "", "سيرم", "0", "غير متوفر", "c.jpg", ""],
            ["شامبو زيت الارغان 400 مل", "1250", "مكرر", "10", "متوفر", "d.jpg", ""],
            ["", "50", "بدون اسم", "5", "متوفر", "", ""],
        ]

    def test_products_counted(self):
        report = build_catalog(self.rows, self.header)
        self.assertEqual(len(report.products), 3)
        self.assertEqual(report.duplicates, 1)
        self.assertEqual(len(report.skipped), 1)

    def test_price_parsed(self):
        report = build_catalog(self.rows, self.header)
        self.assertEqual(report.products[0].price, Decimal("1250.00"))
        self.assertEqual(report.products[0].currency, "EGP")

    def test_availability_from_quantity(self):
        report = build_catalog(self.rows, self.header)
        self.assertEqual(report.products[2].availability, "out of stock")

    def test_missing_price_flagged(self):
        report = build_catalog(self.rows, self.header)
        self.assertTrue(any("السعر" in issue for issue in report.issues))

    def test_sku_generated(self):
        report = build_catalog(self.rows, self.header)
        self.assertEqual(report.products[0].sku, "P0001")

    def test_export_rows(self):
        report = build_catalog(self.rows, self.header)
        rows = to_rows(report)
        self.assertEqual(len(rows[0]), 10)
        self.assertEqual(rows[0][5], "1250.00")

    def test_whatsapp_text(self):
        report = build_catalog(self.rows, self.header)
        text = whatsapp_text(report, "متجر جمالك")
        self.assertIn("متجر جمالك", text)
        self.assertIn("شامبو زيت الأرغان", text)
        self.assertIn("غير متوفر حاليًا", text)


class TestText(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(clean_text("مُحَمَّــد   علي"), "محمد علي")

    def test_normalize(self):
        self.assertEqual(normalize("أحمد"), normalize("احمد"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
