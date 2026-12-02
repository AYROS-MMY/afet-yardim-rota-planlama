"""AYROS MMY: afet bölgesi veri modeli ve senaryo araçları."""

import sys

if sys.version_info < (3, 11):
    raise SystemExit(
        f"AYROS için Python 3.11 veya üzeri gerekir; bu bilgisayarda Python "
        f"{sys.version_info.major}.{sys.version_info.minor} çalıştı. "
        "https://www.python.org/downloads/ adresinden güncel sürümü kurun.")
