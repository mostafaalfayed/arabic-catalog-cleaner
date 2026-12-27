"""قلب الأداة: تنظيف كتالوج منتجات عربي وتجهيزه للاستيراد."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal

from .prices import DIGITS, format_price, parse_price

#: أسماء الأعمدة العربية المحتملة -> الحقل الموحّد
FIELD_ALIASES = {
    "title": ("الاسم", "اسم المنتج", "المنتج", "الصنف", "اسم", "title", "name", "product"),
    "description": ("الوصف", "وصف", "تفاصيل", "description", "desc"),
    "price": ("السعر", "الثمن", "سعر", "price", "amount"),
    "quantity": ("الكمية", "المخزون", "quantity", "stock", "qty"),
    "status": ("الحالة", "التوفر", "التوفر", "availability", "status"),
    "link": ("الرابط", "لينك", "link", "url"),
    "image": ("الصورة", "صورة", "image", "image_link", "photo"),
    "brand": ("الماركة", "العلامة", "الماركه", "brand"),
    "sku": ("الكود", "كود", "sku", "code", "id"),
}

IN_STOCK_WORDS = {"متوفر", "متاح", "موجود", "شغال", "in stock", "instock", "yes", "نعم"}
OUT_OF_STOCK_WORDS = {"غير متوفر", "غير متاح", "مش موجود", "نفد", "خلص", "انتهى", "out of stock", "no", "لا"}

DIACRITICS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]")
INVISIBLE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")


def clean_text(text: str) -> str:
    """تنظيف نص عربي: تشكيل، كشيدة، علامات غير مرئية، مسافات."""
    if text is None:
        return ""
    value = INVISIBLE.sub("", str(text)).replace("\u0640", "")
    value = DIACRITICS.sub("", value)
    return re.sub(r"[ \t\u00a0]+", " ", value).strip()


def normalize(text: str) -> str:
    """توحيد للبحث والمقارنة: همزات، ياء، تاء مربوطة، أرقام عربية."""
    value = clean_text(text).translate(DIGITS)
    for form in ("أ", "إ", "آ", "ٱ"):
        value = value.replace(form, "ا")
    return value.replace("ى", "ي").replace("ة", "ه").lower()


@dataclass
class Product:
    """منتج بعد التنظيف."""

    title: str
    price: Decimal | None
    currency: str | None
    availability: str
    description: str = ""
    quantity: Decimal | None = None
    link: str = ""
    image: str = ""
    brand: str = ""
    sku: str = ""
    issues: list = field(default_factory=list)

    @property
    def key(self) -> str:
        return normalize(self.title)


@dataclass
class CatalogReport:
    """نتيجة التنظيف."""

    products: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    duplicates: int = 0
    issues: list = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues


def detect_columns(header) -> dict:
    """معرفة أي عمود يقابل أي حقل، من الأسماء العربية أو الإنجليزية."""
    mapping = {}
    for index, name in enumerate(header):
        cleaned = normalize(name).replace("_", " ")
        for field_name, aliases in FIELD_ALIASES.items():
            if field_name in mapping:
                continue
            if any(cleaned == normalize(alias) or normalize(alias) in cleaned for alias in aliases):
                mapping[field_name] = index
                break
    return mapping


def availability_from(status: str, quantity: Decimal | None) -> str:
    """تحديد حالة التوفر من نص الحالة أو الكمية."""
    value = normalize(status)
    if value in {normalize(word) for word in OUT_OF_STOCK_WORDS}:
        return "out of stock"
    if value in {normalize(word) for word in IN_STOCK_WORDS}:
        return "in stock"
    if quantity is not None:
        return "in stock" if quantity > 0 else "out of stock"
    return "in stock"


def build_catalog(rows, header) -> CatalogReport:
    """تحويل صفوف CSV إلى كتالوج نظيف مع تقرير بالمشاكل."""
    mapping = detect_columns(header)
    report = CatalogReport()
    if "title" not in mapping or "price" not in mapping:
        report.issues.append("الملف لازم يكون فيه عمود للاسم وعمود للسعر")
        return report

    seen = {}
    for line_number, row in enumerate(rows, start=2):
        def get(name):
            index = mapping.get(name)
            if index is None or index >= len(row):
                return ""
            return row[index]

        title = clean_text(get("title"))
        if not title:
            report.skipped.append(f"صف {line_number}: بدون اسم منتج")
            continue

        amount, currency = parse_price(get("price"))
        quantity_text = clean_text(get("quantity"))
        quantity = None
        if quantity_text:
            digits = re.sub(r"[^\d.]", "", quantity_text.translate(
                {ord(ch): str(i) for i, ch in enumerate("٠١٢٣٤٥٦٧٨٩")}))
            quantity = Decimal(digits) if digits else None

        product = Product(
            title=title,
            price=amount,
            currency=currency,
            availability=availability_from(get("status"), quantity),
            description=clean_text(get("description")),
            quantity=quantity,
            link=clean_text(get("link")),
            image=clean_text(get("image")),
            brand=clean_text(get("brand")),
            sku=clean_text(get("sku")),
        )

        if amount is None:
            product.issues.append(f"صف {line_number}: السعر مش مقروء ({get('price')!r})")
            report.issues.append(product.issues[-1])
        if not product.image:
            product.issues.append(f"صف {line_number}: مفيش صورة")

        if product.key in seen:
            report.duplicates += 1
            product.issues.append(f"صف {line_number}: مكرر مع «{seen[product.key]}»")
            report.issues.append(product.issues[-1])
            continue

        seen[product.key] = title
        report.products.append(product)

    # أكواد تلقائية لو مش موجودة
    for index, product in enumerate(report.products, start=1):
        if not product.sku:
            product.sku = f"P{index:04d}"
        if not product.currency:
            product.currency = "EGP"
    return report


EXPORT_COLUMNS = ["id", "title", "description", "availability", "condition", "price",
                  "currency", "link", "image_link", "brand"]


def to_rows(report: CatalogReport) -> list:
    """تحويل الكتالوج النظيف إلى صفوف جاهزة للكتابة في CSV."""
    rows = []
    for product in report.products:
        rows.append([
            product.sku,
            product.title,
            product.description,
            product.availability,
            "new",
            "" if product.price is None else f"{product.price:.2f}",
            product.currency or "",
            product.link,
            product.image,
            product.brand,
        ])
    return rows


def whatsapp_text(report: CatalogReport, store_name: str = "") -> str:
    """نص كتالوج جاهز للإرسال على واتساب."""
    lines = []
    if store_name:
        lines.append(f"*{store_name}*")
        lines.append("")
    for product in report.products:
        price = format_price(product.price, product.currency or "EGP") if product.price is not None else "السعر عند الطلب"
        line = f"• {product.title} — {price}"
        if product.availability == "out of stock":
            line += " (غير متوفر حاليًا)"
        lines.append(line)
    lines.append("")
    lines.append(f"عدد المنتجات: {len(report.products)}")
    return "\n".join(lines)
