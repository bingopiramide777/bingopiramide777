"""Proveedores de IA unificados: Groq, Ollama y Gemini.

Abstrae la llamada a distintos modelos para que Glenis pueda usar cualquiera
sin cambiar su lÃ³gica de herramientas ni de conversaciÃ³n.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass
class RespuestaIA:
    """Respuesta normalizada de cualquier proveedor."""
    contenido: str
    llamadas_herramienta: list[dict] | None = None


class ErrorProveedorIA(Exception):
    """Error al contactar con un proveedor de IA."""


class ProveedorBase:
    """Interfaz base para proveedores de IA."""

    def __init__(self, clave: str, modelo: str) -> None:
        self.clave = clave
        self.modelo = modelo

    @property
    def nombre(self) -> str:
        raise NotImplementedError

    def configurado(self) -> bool:
        return bool(self.clave)

    def conversar(
        self,
        mensajes: list[dict],
        herramientas: list[dict],
        temperatura: float = 0.3,
        max_tokens: int = 900,
    ) -> RespuestaIA:
        raise NotImplementedError


class ProveedorGroq(ProveedorBase):
    """Proveedor Groq (API compatible con OpenAI)."""

    URL = "https://api.groq.com/openai/v1/chat/completions"
    CABECERAS_BASE = {"Content-Type": "application/json", "User-Agent": "BingoPiramide777/1.0"}

    @property
    def nombre(self) -> str:
        return "Groq"

    def conversar(
        self,
        mensajes: list[dict],
        herramientas: list[dict],
        temperatura: float = 0.3,
        max_tokens: int = 900,
    ) -> RespuestaIA:
        if not self.configurado():
            raise ErrorProveedorIA("GROQ_API_KEY no configurada")

        cuerpo = {
            "model": self.modelo,
            "messages": mensajes,
            "tools": herramientas,
            "tool_choice": "auto",
            "temperature": temperatura,
            "max_tokens": max_tokens,
        }
        peticion = urllib.request.Request(
            self.URL,
            data=json.dumps(cuerpo).encode("utf-8"),
            headers={**self.CABECERAS_BASE, "Authorization": f"Bearer {self.clave}"},
        )
        try:
            with urllib.request.urlopen(peticion, timeout=300) as r:
                datos = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detalle = ""
            try:
                detalle = json.loads(exc.read().decode("utf-8")).get("error", {}).get("message", "")
            except Exception:
                pass
            raise ErrorProveedorIA(f"Groq error {exc.code}: {detalle}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ErrorProveedorIA(f"No se pudo contactar con Groq: {exc}") from None

        mensaje = datos["choices"][0]["message"]
        return RespuestaIA(
            contenido=(mensaje.get("content") or "").strip(),
            llamadas_herramienta=mensaje.get("tool_calls"),
        )


class ProveedorOllama(ProveedorBase):
    """Proveedor Ollama (modelos locales)."""

    def __init__(self, clave: str, modelo: str, host: str | None = None) -> None:
        super().__init__(clave, modelo)
        self.host = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")

    @property
    def nombre(self) -> str:
        return "Ollama"

    def configurado(self) -> bool:
        return True

    def conversar(
        self,
        mensajes: list[dict],
        herramientas: list[dict],
        temperatura: float = 0.3,
        max_tokens: int = 900,
    ) -> RespuestaIA:
        url = f"{self.host}/api/chat"
        cuerpo = {
            "model": self.modelo,
            "messages": mensajes,
            "tools": herramientas,
            "stream": False,
            "options": {"temperature": temperatura, "num_predict": max_tokens},
        }
        peticion = urllib.request.Request(
            url,
            data=json.dumps(cuerpo).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(peticion, timeout=300) as r:
                datos = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detalle = ""
            try:
                detalle = exc.read().decode("utf-8")
            except Exception:
                pass
            raise ErrorProveedorIA(f"Ollama error {exc.code}: {detalle}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ErrorProveedorIA(f"No se pudo contactar con Ollama: {exc}") from None

        mensaje = datos.get("message", {})
        return RespuestaIA(
            contenido=(mensaje.get("content") or "").strip(),
            llamadas_herramienta=mensaje.get("tool_calls"),
        )


def _esquema_gemini(esquema):
    """Adapta un JSON Schema de herramienta al formato que exige Gemini.

    Gemini no admite ``type`` como lista (p. ej. ``["string", "null"]``) ni
    ``additionalProperties``; los convierte a un tipo simple con ``nullable``.
    """
    if not isinstance(esquema, dict):
        return esquema
    limpio = {}
    for clave, valor in esquema.items():
        if clave in ("$schema", "additionalProperties"):
            continue
        if clave == "type":
            if isinstance(valor, list):
                tipos = [t for t in valor if t != "null"]
                limpio["type"] = tipos[0] if tipos else "string"
                if "null" in valor:
                    limpio["nullable"] = True
            else:
                limpio["type"] = valor
        elif clave == "properties" and isinstance(valor, dict):
            limpio["properties"] = {k: _esquema_gemini(v) for k, v in valor.items()}
        elif clave == "items":
            limpio["items"] = _esquema_gemini(valor)
        else:
            limpio[clave] = valor
    return limpio


class ProveedorGemini(ProveedorBase):
    """Proveedor Google Gemini (API REST)."""

    URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    @property
    def nombre(self) -> str:
        return "Gemini"

    def _url(self, accion: str) -> str:
        return f"{self.URL_BASE}/{self.modelo}:{accion}?key={self.clave}"

    def configurado(self) -> bool:
        return bool(self.clave)

    def conversar(
        self,
        mensajes: list[dict],
        herramientas: list[dict],
        temperatura: float = 0.3,
        max_tokens: int = 900,
    ) -> RespuestaIA:
        if not self.configurado():
            raise ErrorProveedorIA("GEMINI_API_KEY no configurada")

        contents = []
        for m in mensajes:
            role = m["role"]
            if role == "system":
                role = "user"
            elif role == "assistant":
                role = "model"
            parts = [{"text": m.get("content", "")}]
            if "tool_calls" in m:
                for tc in m["tool_calls"]:
                    parts.append({
                        "functionCall": {
                            "name": tc["function"]["name"],
                            "args": json.loads(tc["function"].get("arguments", "{}")),
                        }
                    })
            contents.append({"role": role, "parts": parts})

        herramientas_gemini = []
        for h in herramientas:
            fn = h["function"]
            herramientas_gemini.append({
                "name": fn["name"],
                "description": fn["description"],
                "parameters": _esquema_gemini(fn.get("parameters") or {}),
            })

        cuerpo = {
            "contents": contents,
            "tools": [{"functionDeclarations": herramientas_gemini}] if herramientas_gemini else [],
            "generationConfig": {
                "temperature": temperatura,
                "maxOutputTokens": max_tokens,
            },
        }

        peticion = urllib.request.Request(
            self._url("generateContent"),
            data=json.dumps(cuerpo).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(peticion, timeout=300) as r:
                datos = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detalle = ""
            try:
                detalle = json.loads(exc.read().decode("utf-8")).get("error", {}).get("message", "")
            except Exception:
                pass
            raise ErrorProveedorIA(f"Gemini error {exc.code}: {detalle}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ErrorProveedorIA(f"No se pudo contactar con Gemini: {exc}") from None

        candidato = datos.get("candidates", [{}])[0]
        contenido = ""
        llamadas = None
        for part in candidato.get("content", {}).get("parts", []):
            if "text" in part:
                contenido += part["text"]
            if "functionCall" in part:
                fc = part["functionCall"]
                if llamadas is None:
                    llamadas = []
                llamadas.append({
                    "id": f"call_{int(time.time() * 1000)}",
                    "type": "function",
                    "function": {"name": fc["name"], "arguments": json.dumps(fc.get("args", {}))},
                })

        return RespuestaIA(contenido=contenido.strip(), llamadas_herramienta=llamadas)


def crear_proveedor(
    proveedor: str,
    clave: str | None = None,
    modelo: str | None = None,
    **kwargs,
) -> ProveedorBase:
    """FÃ¡brica de proveedores de IA."""
    proveedor = proveedor.lower()
    if proveedor == "groq":
        return ProveedorGroq(
            clave=clave or os.environ.get("GROQ_API_KEY", ""),
            modelo=modelo or os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b"),
        )
    if proveedor == "ollama":
        return ProveedorOllama(
            clave="",  # Ollama no usa clave
            modelo=modelo or os.environ.get("OLLAMA_MODEL", "llama3.1:70b"),
            host=kwargs.get("host"),
        )
    if proveedor == "gemini":
        return ProveedorGemini(
            clave=clave or os.environ.get("GEMINI_API_KEY", ""),
            modelo=modelo or os.environ.get("GEMINI_MODEL", "gemini-1.5-pro"),
        )
    raise ValueError(f"Proveedor desconocido: {proveedor}")


def proveedor_desde_entorno() -> ProveedorBase:
    """Crea el proveedor segÃºn variables de entorno (IA_PROVEEDOR)."""
    prov = (os.environ.get("IA_PROVEEDOR") or "groq").lower()
    return crear_proveedor(prov)
