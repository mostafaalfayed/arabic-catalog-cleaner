"""قراءة الأسعار المكتوبة بالعربي: أرقام عربية، عملات، وكلمات."""

from __future__ import annotations

import re
from decimal import Decimal

ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
EASTERN_ARABIC = "۰۱۲۳۴۵۶۷۸۹"
DIGITS = {ord(ch): str(i) for i, ch in enumerate(ARABIC_INDIC)}
DIGITS.update({ord(ch): str(i) for i, ch in enumerate(EASTERN_ARABIC)})
DIGITS.update({ord("\u066c"): "", ord("\u066b"): ".", ord("\u00a0"): " "})

#: العملات الشائعة: كلمة أو رمز -> كود
CURRENCY_WORDS = {
    "ج.م": "EGP", "جم": "EGP", "جنيه": "EGP", "جنيهًا": "EGP", "جنيهات": "EGP", "EGP": "EGP",
    "ر.س": "SAR", "ريال": "SAR", "ريالات": "SAR", "SAR": "SAR",
    "د.إ": "AED", "درهم": "AED", "دراهم": "AED", "AED": "AED",
    "د.ك": "KWD", "دينار": "KWD", "KWD": "KWD",
    "ر.ق": "QAR", "QAR": "QAR",
    "$": "USD", "دولار": "USD", "USD": "USD",
    "€": "EUR", "يورو": "EUR", "EUR": "EUR",
}

#: كلمات بتعني إن السعر مش مكتوب
NO_PRICE = {"مجانا", "مجانًا", "بالمجان", "free", "تواصل", "عند الطلب", "-", ""}


def parse_price(text) -> tuple:
    """تحليل سعر مكتوب بالعربي. يرجّع (المبلغ، العملة) أو (None، None).

    >>> parse_price("١٬٢٥٠٫٥٠ ج.م")
    (Decimal('1250.50'), 'EGP')
    """
    if text is None:
        return None, None
    raw = str(text).strip()
    if raw.lower() in NO_PRICE:
        return None, None

    value = raw.translate(DIGITS)
    value = value.replace("٫", ".").replace("٬", "")
    currency = None
    for word, code in sorted(CURRENCY_WORDS.items(), key=lambda item: -len(item[0])):
        if word in value or word.lower() in value.lower():
            currency = code
            value = re.sub(re.escape(word), " ", value, flags=re.IGNORECASE)
            break

    match = re.search(r"\d+(?:[.,]\d+)?", value)
    if not match:
        return None, currency
    number = match.group(0).replace(",", "")
    try:
        amount = Decimal(number).quantize(Decimal("0.01"))
    except Exception:
        return None, currency
    return amount, currency


def format_price(amount, currency: str = "EGP") -> str:
    """تنسيق السعر للعرض: 1250.50 EGP."""
    if amount is None:
        return ""
    return f"{Decimal(amount).quantize(Decimal('0.01'))} {currency}"
