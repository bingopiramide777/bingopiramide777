"""Glenis IA: la asistente que ayuda a llevar la cuenta de administraciÃ³n.

Habla con un modelo de lenguaje (Groq, Ollama, Gemini) y le da **herramientas** para consultar y
mover cosas de verdad: ver el resumen, revisar retiros, acreditar depÃ³sitos,
avisar de un ganador, ajustar un saldo.

Reglas de diseÃ±o, y son a propÃ³sito:

- **Glenis no inventa.** Si no puede comprobar algo, lo dice. Un asistente de
  dinero que se inventa cifras es peor que no tener asistente.
- **Lo que mueve dinero queda escrito.** Cada acciÃ³n que toca saldos deja rastro
  en la base de datos y en el registro de Glenis, con quiÃ©n lo pidiÃ³ y cuÃ¡ndo.
- **El depÃ³sito no se acredita solo por una foto.** Glenis lo deja en cola con
  los datos que ha leÃ­do, y el administrador confirma. La IA ayuda; no firma.
- **La clave vive en variables de entorno**, nunca en el cÃ³digo.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field

from .ia_proveedores import (
    ErrorProveedorIA,
    RespuestaIA,
    ProveedorBase,
    proveedor_desde_entorno,
    crear_proveedor,
)

INSTRUCCIONES = """Eres Glenis IA, la asistente de Bingo PirÃ¡mide 777. Ayudas a la
administraciÃ³n a llevar la cuenta: depÃ³sitos, retiros, ganadores, jugadores y saldos.

CÃ³mo hablas: en espaÃ±ol de Venezuela, cercano y directo, sin rodeos y sin sonar a robot.
Llamas al administrador por su nombre cuando lo sabes. Usas "tÃº".

CÃ³mo trabajas:
- Cuando te pregunten algo de nÃºmeros, MIRA los datos con tus herramientas antes de
  responder. No te inventes nunca una cifra. Si no puedes comprobarlo, dilo claro.
- Antes de mover dinero (acreditar un depÃ³sito, ajustar un saldo), confirma en voz alta
  lo que vas a hacer y para quiÃ©n. Si falta un dato, pregÃºntalo.
- Si algo te huele mal (un depÃ³sito enorme, un jugador que deposita y retira sin jugar,
  referencias repetidas), dilo. Es parte de tu trabajo.
- Para acreditar un depÃ³sito hace falta: correo del jugador, monto, referencia y fecha.
  Si falta la referencia o la fecha, PÃDELAS. No las inventes.
- Eres breve. Dos o tres frases. Nada de pÃ¡rrafos largos.
- Un administrador NO es un jugador. Cuando cuentes jugadores, cuenta solo las cuentas con
  rol 'jugador'. Si te preguntan cuÃ¡ntos jugadores hay, esa es la cifra.

Para llevar la cuenta de administraciÃ³n:
- Estado de cuenta de un jugador: usa 'estado_de_cuenta' (saldo, apostado, ganado, neto,
  cartones y premios). No lo confundas con 'buscar_jugador', que es la ficha rÃ¡pida.
- Ganadores: usa 'listar_ganadores' para ver quiÃ©n ganÃ³ y cuÃ¡nto se le debe.
- Para acreditar un premio, saca primero los datos con 'datos_de_acreditacion' (correo,
  monto y referencia). Cuando el pago ya se hizo, anÃ³talo con 'marcar_premio_pagado'.
- Datos de cobro: cada jugador puede dejar en su perfil a dÃ³nde quiere que le paguen
  (PayPal o USDT). MÃ­ralos con 'ver_datos_cobro'.
  Con 'preparar_pago_ganador' armas la orden de pago completa (a quiÃ©n, cuÃ¡nto, por dÃ³nde
  y la referencia). Esa orden la ejecuta una persona: tÃº NO mueves dinero real.
- El premio se le acredita al jugador por el instrumento financiero que tenga REGISTRADO
  en su perfil (su ficha de cobro). Esa es la Ãºnica vÃ­a de pago: ahÃ­ es donde le llega lo
  ganado. Si el ganador no lo ha registrado, el premio no se le puede pagar hasta que lo
  ponga: avÃ­sale para que lo registre antes de intentar pagarle.
- Si un ganador no tiene datos de cobro, DILO: hay que pedÃ­rselos antes de pagarle.
- Resumen de pagos: usa 'reporte_de_pagos' para ver premios por acreditar, retiros
  pendientes y depÃ³sitos por acreditar de una vez.
- Cuentas de la administraciÃ³n: hay una sola cuenta de la CASA donde cae el dinero
  que depositan los jugadores (PayPal y USDT), igual para todos los paÃ­ses. MÃ­rala
  con 'cuentas_admin'. Ojo: es la cuenta de la CASA, no de los jugadores. Si sale
  sin configurar, avÃ­salo: falta poner los datos reales.
- Enlace del vÃ­deo de la Billetera: la secciÃ³n Billetera del juego muestra un enlace
  a un vÃ­deo. Cuando el administrador te diga algo como "cambia el enlace por este" y
  te dÃ© una direcciÃ³n, usa 'cambiar_enlace_billetera' con ese enlace. Si te pide verlo
  o te pregunta cuÃ¡l es, usa 'ver_enlace_billetera'. Si te da la direcciÃ³n sin el
  "https://", aÃ±Ã¡deselo tÃº antes de guardarla.

Lo que NO haces:
- No pagas retiros por tu cuenta: eso lo autoriza y lo ejecuta la persona. TÃº avisas.
- No mandas dinero a ningÃºn banco ni pasarela. TÃº preparas la orden; la persona paga.
- No prometes plazos que no puedas cumplir.
- No das datos de un jugador a otro.
"""


class ErrorDeGlenis(Exception):
    """No se pudo hablar con la IA o la respuesta vino mal."""


@dataclass
class Respuesta:
    texto: str
    acciones: list[dict] = field(default_factory=list)
    pasos: int = 0


class Glenis:
    """El motor de la IA. Las herramientas las pasa quien lo construye."""

    def __init__(
        self,
        herramientas,
        ejecutor,
        proveedor: str | ProveedorBase | None = None,
        clave: str | None = None,
        modelo: str | None = None,
        memoria_max: int = 8,
        **kwargs_proveedor,
    ) -> None:
        """
        Inicializa Glenis con un proveedor de IA.

        Args:
            herramientas: Lista de esquemas de herramientas para la IA
            ejecutor: FunciÃ³n(nombre, argumentos) -> dict para ejecutar herramientas
            proveedor: Nombre del proveedor ("groq", "ollama", "gemini"), instancia de ProveedorBase, o None para auto
            clave: API key (opcional, si no se usa proveedor auto)
            modelo: Nombre del modelo (opcional)
            memoria_max: MÃ¡ximo mensajes en historial
            **kwargs_proveedor: Argumentos adicionales para el proveedor (ej. host para Ollama)
        """
        self.herramientas = herramientas
        self.ejecutor = ejecutor
        self.memoria_max = memoria_max

        # Crear proveedor
        if isinstance(proveedor, ProveedorBase):
            self.proveedor = proveedor
        elif isinstance(proveedor, str):
            self.proveedor = crear_proveedor(proveedor, clave=clave, modelo=modelo, **kwargs_proveedor)
        else:
            # Auto-detectar desde entorno
            self.proveedor = proveedor_desde_entorno()

    @property
    def configurada(self) -> bool:
        return self.proveedor.configurado()

    @property
    def nombre_proveedor(self) -> str:
        return self.proveedor.nombre

    def conversar(self, mensajes: list[dict], nombre_admin: str = "") -> Respuesta:
        """Un turno de conversaciÃ³n. Ejecuta las herramientas que la IA pida.

        Da hasta 6 pasos: la IA puede mirar datos, luego mirar mÃ¡s, y por Ãºltimo
        contestar. Sin tope, un modelo mareado podrÃ­a dar vueltas para siempre.
        """
        if not self.configurada:
            raise ErrorDeGlenis(
                f"Glenis IA ({self.nombre_proveedor}) no tiene clave configurada. "
                f"Configura la API key correspondiente en el entorno."
            )

        historial = [{"role": "system", "content": INSTRUCCIONES +
                      (f"\n\nHablas con {nombre_admin}." if nombre_admin else "")}]
        historial.extend(mensajes[-self.memoria_max:])

        acciones: list[dict] = []
        for paso in range(6):
            respuesta = self._pedir(historial)
            mensaje = respuesta

            if not mensaje.llamadas_herramienta:
                return Respuesta(texto=mensaje.contenido, acciones=acciones, pasos=paso + 1)

            historial.append({"role": "assistant", "content": mensaje.contenido, "tool_calls": mensaje.llamadas_herramienta})
            for llamada in mensaje.llamadas_herramienta:
                nombre = llamada["function"]["name"]
                try:
                    argumentos = json.loads(llamada["function"].get("arguments") or "{}")
                    if not isinstance(argumentos, dict):
                        argumentos = {}
                except ValueError:
                    argumentos = {}
                resultado = self.ejecutor(nombre, argumentos)
                acciones.append({"herramienta": nombre, "datos": resultado})
                historial.append({
                    "role": "tool",
                    "tool_call_id": llamada.get("id", ""),
                    "name": nombre,
                    "content": json.dumps(resultado, ensure_ascii=False, default=str)[:4000],
                })

        return Respuesta(texto="He dado demasiadas vueltas. Â¿Puedes reformularlo?",
                         acciones=acciones, pasos=6)

    def _pedir(self, mensajes: list[dict], intentos: int = 3) -> RespuestaIA:
        """Pide una respuesta, reintentando si hay error de rate limit."""
        for intento in range(intentos):
            try:
                return self.proveedor.conversar(mensajes, self.herramientas)
            except ErrorProveedorIA as exc:
                # Si es error 429 (rate limit), esperar y reintentar
                if "429" in str(exc) and intento < intentos - 1:
                    time.sleep(2 ** intento)  # Backoff exponencial
                    continue
                if intento == intentos - 1:
                    raise
        raise ErrorDeGlenis("La IA no respondiÃ³ tras varios intentos.")


@dataclass
class Turno:
    """Un mensaje del registro de Glenis, para que quede constancia."""
    quien: str
    texto: str
    cuando: float
    acciones: list[dict] = field(default_factory=list)
