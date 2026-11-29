"""Shared constants used by models and validators."""
ACCOUNT_TYPES = ("bank", "cash", "e_wallet", "savings")
CATEGORY_TYPES = ("income", "expense")

# Numeric(15, 2): max 13 digits before the decimal point.
MONEY_MAX = 10**13

DEFAULT_CATEGORIES = {
    "income": ["Gaji", "Bonus", "Investasi", "Hadiah", "Pemasukan Lainnya"],
    "expense": [
        "Makanan & Minuman",
        "Transportasi",
        "Belanja",
        "Tagihan",
        "Hiburan",
        "Kesehatan",
        "Pendidikan",
        "Cicilan & Utang",
        "Sosial & Donasi",
        "Pengeluaran Lainnya",
    ],
}

BUDGET_BUCKET_KINDS = ("spend", "save")
BUDGET_MAX_BUCKETS = 8

# Indonesia (WIB) has no daylight saving, so a fixed UTC+7 offset is exact and needs no tzdata.
APP_UTC_OFFSET_HOURS = 7
