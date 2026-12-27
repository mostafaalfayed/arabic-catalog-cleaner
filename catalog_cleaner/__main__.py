"""سطر الأوامر: python -m catalog_cleaner products.csv -o clean.csv"""

import argparse
import csv
import sys

from .catalog import EXPORT_COLUMNS, build_catalog, to_rows, whatsapp_text


def read_rows(path):
    """قراءة CSV مع اكتشاف الترميز."""
    for encoding in ("utf-8-sig", "utf-8", "cp1256"):
        try:
            with open(path, encoding=encoding, newline="") as handle:
                rows = list(csv.reader(handle))
            if rows:
                return rows[0], rows[1:]
        except UnicodeDecodeError:
            continue
    raise ValueError("مش قادر أقرا ترميز الملف")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="catalog_cleaner",
        description="تنظيف كتالوج منتجات عربي: أسعار، توفر، تكرار، وتجهيز CSV ونص واتساب",
    )
    parser.add_argument("source", help="ملف الكتالوج (CSV)")
    parser.add_argument("-o", "--output", help="ملف CSV النظيف")
    parser.add_argument("--whatsapp", help="ملف نص الكتالوج للواتساب")
    parser.add_argument("--store-name", default="", help="اسم المتجر في نص واتساب")
    parser.add_argument("--report", help="ملف تقرير بالمشاكل")
    args = parser.parse_args(argv)

    header, rows = read_rows(args.source)
    report = build_catalog(rows, header)

    if args.output:
        with open(args.output, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(EXPORT_COLUMNS)
            writer.writerows(to_rows(report))

    if args.whatsapp:
        with open(args.whatsapp, "w", encoding="utf-8") as handle:
            handle.write(whatsapp_text(report, args.store_name))

    lines = [
        f"منتجات صالحة: {len(report.products)}",
        f"صفوف متجاهلة: {len(report.skipped)}",
        f"مكرر: {report.duplicates}",
        f"ملاحظات: {len(report.issues)}",
    ]
    lines.extend(f"  - {issue}" for issue in report.issues)
    text = "\n".join(lines)
    print(text)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    return 0 if report.products else 1


if __name__ == "__main__":
    sys.exit(main())
