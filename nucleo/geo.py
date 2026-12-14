"""Geolocalización por IP para elegir país e idioma inicial.

El jugador puede cambiar el país y el idioma cuando quiera; esto solo decide
el valor inicial cuando no hay una elección guardada. La IP se envía al
servicio público ipwho.is únicamente para obtener país, región, ciudad y zona
horaria; no se guarda en la base de datos. Las IP privadas (pruebas, local) no
se consultan y, si el servicio falla, la app sigue con ``Accept-Language``.
"""

from __future__ import annotations

import ipaddress
import json
import os
import threading
import time
import urllib.parse
import urllib.request

_API = "https://ipwho.is/{ip}"
_TTL = 24 * 3600
_TTL_FALLO = 10 * 60
_TIMEOUT = 2.5
_MAX_CACHE = 2048

_cache: dict[str, tuple[float, dict | None]] = {}
_lock = threading.Lock()


def activo() -> bool:
    """Se puede apagar con ``BINGO_GEO_IP=0`` (pruebas o despliegues sin salida)."""
    return (os.environ.get("BINGO_GEO_IP") or "1").strip().lower() not in (
        "0", "no", "false", "off")


def es_ip_publica(ip: str | None) -> bool:
    if not ip:
        return False
    try:
        direccion = ipaddress.ip_address(str(ip).strip())
    except ValueError:
        return False
    return not (
        direccion.is_private
        or direccion.is_loopback
        or direccion.is_link_local
        or direccion.is_reserved
        or direccion.is_multicast
        or direccion.is_unspecified
    )


def ip_de(cabeceras) -> str | None:
    """Saca la IP del cliente de las cabeceras del proxy, sin confiar en una sola.

    Render y la mayoría de proxys mandan ``X-Forwarded-For``; Cloudflare añade
    ``CF-Connecting-IP``. Se recorren en orden y se queda la primera IP pública.
    """
    for nombre in ("CF-Connecting-IP", "X-Real-IP", "X-Forwarded-For"):
        valor = cabeceras.get(nombre)
        if not valor:
            continue
        for trozo in str(valor).split(","):
            ip = trozo.strip()
            if es_ip_publica(ip):
                return ip
    return None


def _consultar(ip: str) -> dict | None:
    url = _API.format(ip=urllib.parse.quote(ip, safe=""))
    peticion = urllib.request.Request(
        url, headers={"User-Agent": "BingoPiramide777/1.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=_TIMEOUT) as respuesta:
            datos = json.load(respuesta)
    except Exception:
        return None
    if not isinstance(datos, dict) or not datos.get("success"):
        return None
    zona = datos.get("timezone")
    if isinstance(zona, dict):
        zona = zona.get("id") or ""
    return {
        "pais": str(datos.get("country_code") or "").strip().upper(),
        "region": str(datos.get("region") or "").strip(),
        "ciudad": str(datos.get("city") or "").strip(),
        "zona": str(zona or "").strip(),
    }


def geolocalizar(ip: str | None) -> dict | None:
    """Devuelve ``{pais, region, ciudad, zona}`` o ``None`` si no se puede."""
    if not activo() or not es_ip_publica(ip):
        return None
    ip = str(ip).strip()
    ahora = time.time()
    with _lock:
        guardado = _cache.get(ip)
        if guardado:
            ttl = _TTL if guardado[1] else _TTL_FALLO
            if ahora - guardado[0] < ttl:
                return guardado[1]
    datos = _consultar(ip)
    with _lock:
        _cache[ip] = (ahora, datos)
        if len(_cache) > _MAX_CACHE:
            for clave, (cuando, _) in list(_cache.items()):
                if ahora - cuando > _TTL:
                    _cache.pop(clave, None)
    return datos


def pais_de_ip(ip: str | None) -> str | None:
    datos = geolocalizar(ip)
    if not datos:
        return None
    from nucleo import paises

    code = datos.get("pais") or ""
    return code if paises.es_pais_valido(code) else None


def idioma_para_pais(code: str | None) -> str | None:
    from nucleo import idiomas

    return idiomas.idioma_para_pais(code)
