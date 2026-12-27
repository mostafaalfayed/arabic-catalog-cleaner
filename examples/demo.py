"""أمثلة سريعة على تنظيف كتالوج المنتجات."""

import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from catalog_cleaner import build_catalog, parse_price, to_rows, whatsapp_text

here = pathlib.Path(__file__).parent
with open(here / "catalog-messy.csv", encoding="utf-8-sig", newline="") as handle:
    rows = list(csv.reader(handle))
header, body = rows[0], rows[1:]
report = build_catalog(body, header)

print("أسعار مقروءة:", parse_price("١٬٢٥٠٫٥٠ ج.م"), parse_price("240 جنيه"))
print()
print("منتجات صالحة:", len(report.products), "· مكرر:", report.duplicates,
      "· متجاهل:", len(report.skipped))
for product in report.products:
    print(f"  {product.sku}  {product.title:<30} {product.price} {product.currency}  {product.availability}")
print()
print("ملاحظات:")
for issue in report.issues:
    print("  -", issue)
print()
print(whatsapp_text(report, "متجر جمالك"))
