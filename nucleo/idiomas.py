"""Idiomas de la interfaz.

La app se juega en varios países y por gente de cualquier origen: un jugador
chino en Estados Unidos tiene que poder leer la mesa en chino. El idioma es
independiente del país: el país decide la moneda y el método de cobro; el idioma
decide los textos.

Igual que el país, el idioma activo vive en una variable de contexto por petición
para que el servidor y el frontend no tengan que pasarlo por cada llamada.

Los textos traducidos viven en el frontend (``web/static/i18n.js``); aquí solo se
declara el catálogo, la detección por cabecera y el idioma activo.
"""

from __future__ import annotations

import contextvars
from dataclasses import dataclass

IDIOMA_POR_DEFECTO = "es"


@dataclass(frozen=True)
class Idioma:
    code: str
    nombre: str      # Nombre del idioma en su propio idioma (para el selector).
    locale: str      # Etiqueta BCP-47 para formatear fechas y números.
    bandera: str

    def a_dict(self) -> dict:
        return {"code": self.code, "name": self.nombre, "locale": self.locale,
                "flag": self.bandera}


IDIOMAS: tuple[Idioma, ...] = (
    Idioma("es", "Español", "es-VE", "🇪🇸"),
    Idioma("en", "English", "en-US", "🇺🇸"),
    Idioma("zh", "中文", "zh-CN", "🇨🇳"),
    Idioma("pt", "Português", "pt-BR", "🇧🇷"),
    Idioma("fr", "Français", "fr-FR", "🇫🇷"),
    Idioma("de", "Deutsch", "de-DE", "🇩🇪"),
    Idioma("it", "Italiano", "it-IT", "🇮🇹"),
    Idioma("ru", "Русский", "ru-RU", "🇷🇺"),
    Idioma("ar", "العربية", "ar-SA", "🇸🇦"),
    Idioma("hi", "हिन्दी", "hi-IN", "🇮🇳"),
    Idioma("ja", "日本語", "ja-JP", "🇯🇵"),
    Idioma("ko", "한국어", "ko-KR", "🇰🇷"),
    Idioma("id", "Bahasa Indonesia", "id-ID", "🇮🇩"),
    Idioma("tr", "Türkçe", "tr-TR", "🇹🇷"),
)

# Primeras letras de la cabecera Accept-Language -> nuestro código. Se mira el
# idioma base ("zh-CN" -> "zh") porque los navegadores mandan variantes.
PREFIJOS: dict[str, str] = {
    "es": "es", "en": "en", "zh": "zh", "pt": "pt", "fr": "fr", "de": "de",
    "it": "it", "ru": "ru", "ar": "ar", "hi": "hi", "ja": "ja", "ko": "ko",
    "id": "id", "tr": "tr",
}

# Idioma principal de cada país para cuando el navegador no pide ninguno de los
# que hablamos. Los países que no están aquí usan inglés como idioma
# internacional; sin país, se queda el español.
IDIOMA_POR_PAIS: dict[str, str] = {
    # Español
    "ES": "es", "MX": "es", "AR": "es", "CO": "es", "CL": "es", "PE": "es",
    "VE": "es", "EC": "es", "BO": "es", "PY": "es", "UY": "es", "CR": "es",
    "PA": "es", "DO": "es", "GT": "es", "HN": "es", "SV": "es", "NI": "es",
    "CU": "es", "PR": "es", "GQ": "es",
    # English
    "US": "en", "GB": "en", "CA": "en", "AU": "en", "NZ": "en", "IE": "en",
    "ZA": "en", "SG": "en", "NG": "en", "KE": "en", "GH": "en", "PH": "en",
    "MY": "en",
    # Chinese
    "CN": "zh", "TW": "zh", "HK": "zh", "MO": "zh",
    # Portuguese
    "BR": "pt", "PT": "pt", "AO": "pt", "MZ": "pt", "CV": "pt", "GW": "pt",
    "ST": "pt", "TL": "pt",
    # French
    "FR": "fr", "BE": "fr", "LU": "fr", "MC": "fr", "SN": "fr", "CI": "fr",
    "CM": "fr", "ML": "fr", "BF": "fr", "NE": "fr", "TG": "fr", "BJ": "fr",
    "GA": "fr", "CG": "fr", "CD": "fr", "MG": "fr", "HT": "fr",
    # German
    "DE": "de", "AT": "de", "CH": "de", "LI": "de",
    # Italian
    "IT": "it", "SM": "it", "VA": "it",
    # Russian
    "RU": "ru", "BY": "ru", "KZ": "ru", "KG": "ru",
    # Arabic
    "SA": "ar", "AE": "ar", "EG": "ar", "DZ": "ar", "MA": "ar", "TN": "ar",
    "LY": "ar", "SD": "ar", "JO": "ar", "LB": "ar", "SY": "ar", "IQ": "ar",
    "KW": "ar", "QA": "ar", "BH": "ar", "OM": "ar", "YE": "ar", "PS": "ar",
    "MR": "ar",
    # Hindi
    "IN": "hi",
    # Japanese
    "JP": "ja",
    # Korean
    "KR": "ko", "KP": "ko",
    # Indonesian
    "ID": "id",
    # Turkish
    "TR": "tr",
}


def idioma(code: str | None) -> Idioma | None:
    if not code:
        return None
    code = str(code).strip().lower().replace("_", "-")
    base = code.split("-")[0]
    return next((i for i in IDIOMAS if i.code == base), None)


def es_idioma_valido(code: str | None) -> bool:
    return idioma(code) is not None


def locale_de(code: str | None) -> str:
    i = idioma(code) or idioma(IDIOMA_POR_DEFECTO)
    return i.locale


def idioma_para_pais(code: str | None) -> str | None:
    """Idioma principal del país, o ``None`` si no hay uno declarado."""
    if not code:
        return None
    return IDIOMA_POR_PAIS.get(str(code).strip().upper())


def detectar(accept_language: str | None, pais: str | None = None) -> str:
    """Elige el mejor idioma para una cabecera Accept-Language y un país.

    Primero se respeta el orden de preferencia del navegador. Si no pide ninguno
    de los idiomas que hablamos, se usa el idioma principal del país detectado
    por IP. Los países sin idioma declarado usan inglés como idioma
    internacional; sin país, se queda el español.
    """
    if accept_language:
        for trozo in accept_language.split(","):
            etiqueta = trozo.split(";")[0].strip().lower()
            base = etiqueta.split("-")[0]
            if base in PREFIJOS:
                return PREFIJOS[base]
    if pais:
        return idioma_para_pais(pais) or "en"
    return IDIOMA_POR_DEFECTO


def catalogo() -> dict:
    return {
        "idiomas": [i.a_dict() for i in IDIOMAS],
        "idioma_por_defecto": IDIOMA_POR_DEFECTO,
        "idioma_actual": idioma_actual(),
    }


# ---------------------------------------------------------------------------
# Idioma activo de la petición
# ---------------------------------------------------------------------------

_idioma_actual: contextvars.ContextVar[str] = contextvars.ContextVar(
    "idioma_actual", default=IDIOMA_POR_DEFECTO)


def idioma_actual() -> str:
    return _idioma_actual.get()


def usar_idioma(code: str | None) -> str:
    elegido = code if es_idioma_valido(code) else IDIOMA_POR_DEFECTO
    _idioma_actual.set(elegido)
    return elegido
