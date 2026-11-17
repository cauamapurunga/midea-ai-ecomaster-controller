"""Conversa com o ar-condicionado pela rede local, usando a biblioteca msmart-ng."""

from __future__ import annotations

import asyncio
import math
import threading
import time
from collections.abc import Coroutine
from typing import Any

from msmart.device import AirConditioner as AC

from . import store
from .config import CAPS_FILE, CRED_FILE

# nome usado pelo widget -> (atributo no aparelho, enum com os valores aceitos)
ENUM_FIELDS = {
    "mode": ("operational_mode", AC.OperationalMode),
    "swing": ("swing_mode", AC.SwingMode),
    "v_angle": ("vertical_swing_angle", AC.SwingAngle),
    "h_angle": ("horizontal_swing_angle", AC.SwingAngle),
    "rate": ("rate_select", AC.RateSelect),
}
# nome usado pelo widget -> atributo liga/desliga no aparelho
BOOL_FIELDS = {
    "power": "power_state",
    "eco": "eco",
    "ieco": "ieco",
    "turbo": "turbo",
    "flash": "flash",
    "breeze_away": "breeze_away",
    "purifier": "purifier",
    "follow_me": "follow_me",  # usa o sensor de temperatura do controle remoto em vez do sensor do aparelho
}
OTHER_FIELDS = {"target", "fan", "display", "self_clean", "beep", "timer"}
ACCEPTED_FIELDS = ENUM_FIELDS.keys() | BOOL_FIELDS.keys() | OTHER_FIELDS

ANGLE_FIELDS = ("v_angle", "h_angle")
FAN_ORDER = ("AUTO", "SILENT", "LOW", "MEDIUM", "HIGH", "MAX")
HORIZONTAL_SWINGS = {AC.SwingMode.HORIZONTAL, AC.SwingMode.BOTH}

CAPABILITY_READS = 4          # o ar responde as capacidades em duas partes e às vezes só uma chega
ANGLE_RETRIES = 2             # ele também ignora uma troca de aleta enquanto ela ainda se move
ANGLE_RETRY_DELAY_S = 1.5
MAX_TIMER_MIN = 24 * 60
TIMER_POLL_S = 5
TIMER_RETRY_S = 30
TIMER_GIVE_UP_S = 600         # ar fora do alcance por 10 min depois da hora: desiste


class NotConfigured(RuntimeError):
    """Ainda não há credenciais salvas; rode `ar-midea configurar`."""


def _name(value: Any) -> Any:
    return value.name if hasattr(value, "name") else value


def snapshot(dev: AC) -> dict[str, Any]:
    """Estado do ar no formato que o widget consome."""
    fan = dev.fan_speed
    horizontal = bool(store.pref("horizontal_vanes"))
    swings = [s for s in sorted(dev.supported_swing_modes, key=int) if horizontal or s not in HORIZONTAL_SWINGS]
    rates = sorted(dev.supported_rate_selects, key=int, reverse=True)
    return {
        "power": dev.power_state,
        "mode": _name(dev.operational_mode),
        "target": dev.target_temperature,
        "indoor": dev.indoor_temperature,
        "outdoor": dev.outdoor_temperature,
        "fan": fan.name if isinstance(fan, AC.FanSpeed) else "CUSTOM",
        "fan_pct": None if fan == AC.FanSpeed.AUTO else int(fan),
        "swing": _name(dev.swing_mode),
        "v_angle": _name(dev.vertical_swing_angle),
        "h_angle": _name(dev.horizontal_swing_angle),
        "eco": dev.eco,
        "ieco": dev.ieco,
        "turbo": dev.turbo,
        "flash": dev.flash,
        "breeze_away": dev.breeze_away,
        "purifier": dev.purifier,
        "follow_me": dev.follow_me,
        "display": dev.display_on,
        "rate": _name(dev.rate_select),
        "self_clean": dev.self_clean_active,
        "filter_alert": dev.filter_alert,
        "error": dev.error_code,
        "watts": dev.get_real_time_power_usage(),
        "beep": bool(store.pref("beep")),
        "timer": AirCon.timer_minutes(),
        "min": dev.min_target_temperature,
        "max": dev.max_target_temperature,
        "modes": [m.name for m in dev.supported_operation_modes],
        "fans": sorted((f.name for f in dev.supported_fan_speeds), key=lambda n: FAN_ORDER.index(n) if n in FAN_ORDER else 99),
        "swings": [s.name for s in swings],
        "rates": [r.name for r in rates] if len(rates) > 1 else [],
        "caps": {
            "eco": dev.supports_eco,
            "ieco": dev.supports_ieco,
            "turbo": dev.supports_turbo,
            "flash": dev.supports_flash,
            "breeze_away": dev.supports_breeze_away,
            "purifier": dev.supports_purifier,
            "self_clean": dev.supports_self_clean,
            "display": dev.supports_display_control,
            "v_angle": dev.supports_vertical_swing_angle,
            "h_angle": dev.supports_horizontal_swing_angle and horizontal,
            "follow_me": bool(store.pref("follow_me_button")),
        },
    }


def stage(dev: AC, changes: dict[str, Any]) -> None:
    """Aplica as mudanças pedidas no objeto do aparelho (ainda sem enviar nada pela rede)."""
    unknown = changes.keys() - ACCEPTED_FIELDS
    if unknown:
        raise ValueError(f"Campos desconhecidos: {', '.join(sorted(unknown))}")

    if "beep" in changes:
        store.set_pref("beep", bool(changes["beep"]))
    if "timer" in changes:  # minutos; 0 cancela
        minutes = max(0, min(MAX_TIMER_MIN, int(changes["timer"])))
        store.set_pref("off_at", time.time() + minutes * 60 if minutes else None)
    if changes.get("power") is False:  # desligou: não há mais o que agendar
        store.set_pref("off_at", None)

    # Atributo interno de propósito: o setter público `sound` também enfileira uma propriedade
    # que este tipo de aparelho recusa. O valor só decide se o comando vai com bip ou sem.
    dev._sound = bool(store.pref("beep"))

    for key, (attr, enum) in ENUM_FIELDS.items():
        if key in changes:
            try:
                setattr(dev, attr, enum[changes[key]])
            except KeyError:
                raise ValueError(f"Valor inválido para {key}: {changes[key]!r}") from None
    for key, attr in BOOL_FIELDS.items():
        if key in changes:
            setattr(dev, attr, bool(changes[key]))
    if "target" in changes:
        dev.target_temperature = float(changes["target"])
    if "fan" in changes:
        fan = changes["fan"]
        try:
            dev.fan_speed = AC.FanSpeed[fan] if isinstance(fan, str) else max(1, min(100, int(fan)))
        except KeyError:
            raise ValueError(f"Valor inválido para fan: {fan!r}") from None


class AirCon:
    """Uma conexão com o ar. Todos os métodos assíncronos rodam no mesmo loop e em série."""

    def __init__(self) -> None:
        self._dev: AC | None = None
        self._lock = asyncio.Lock()
        self.state: dict[str, Any] = {}  # último estado lido (a bandeja usa para o texto do ícone)
        self.read_at = 0.0

    async def read(self) -> dict[str, Any]:
        async with self._lock:
            try:
                dev = await self._device()
                await dev.refresh()
                return self._publish(dev)
            except Exception:
                self._dev = None  # força reconexão na próxima chamada
                raise

    async def apply(self, changes: dict[str, Any]) -> dict[str, Any]:
        async with self._lock:
            try:
                dev = await self._device()
                await dev.refresh()
                stage(dev, changes)
                await dev.apply()
                await self._settle_angles(dev, changes)
                if changes.get("self_clean"):
                    await dev.start_self_clean()
                if "display" in changes and bool(changes["display"]) != dev.display_on:
                    await dev.toggle_display()
                await dev.refresh()
                return self._publish(dev)
            except ValueError:
                raise  # pedido inválido: a conexão continua boa
            except Exception:
                self._dev = None
                raise

    async def run_timer(self) -> None:
        """Timer de desligar feito pelo app (o ar não aceita timer pela rede).
        A hora fica salva nas preferências, então sobrevive a reiniciar o app."""
        while True:
            await asyncio.sleep(TIMER_POLL_S)
            off_at = store.pref("off_at")
            if not off_at or time.time() < off_at:
                continue
            if time.time() - off_at > TIMER_GIVE_UP_S:
                store.set_pref("off_at", None)
                continue
            try:
                await self.apply({"power": False})  # desligar também limpa o timer
            except Exception:
                await asyncio.sleep(TIMER_RETRY_S - TIMER_POLL_S)

    @staticmethod
    def timer_minutes() -> int:
        """Minutos que faltam para o timer desligar o ar (0 = sem timer)."""
        off_at = store.pref("off_at")
        return max(1, math.ceil((off_at - time.time()) / 60)) if off_at else 0

    async def _device(self) -> AC:
        if self._dev is None:
            cred = store.load(CRED_FILE)
            if not cred:
                raise NotConfigured("Ar ainda não configurado. Rode: ar-midea configurar")
            dev = AC(ip=cred["ip"], port=cred["port"], device_id=cred["id"])
            if cred.get("token"):
                await dev.authenticate(cred["token"], cred["key"])
            await self._load_capabilities(dev)
            dev.enable_energy_usage_requests = True
            self._dev = dev
        return self._dev

    @staticmethod
    async def _load_capabilities(dev: AC) -> None:
        cached = store.load(CAPS_FILE)
        if cached:
            dev.override_capabilities(cached)
            return
        merged: dict[str, Any] = {}
        for _ in range(CAPABILITY_READS):
            try:
                await dev.get_capabilities()
            except Exception:
                continue
            for key, value in dev.serialize_capabilities().items():
                merged[key] = sorted(set(merged.get(key, [])) | set(value)) if isinstance(value, list) else value
            await asyncio.sleep(0.4)
        if merged:
            dev.override_capabilities(merged)
            if len(merged.get("supported_modes", [])) > 1:  # só guarda uma leitura que pareça completa
                store.save(CAPS_FILE, merged)

    @staticmethod
    async def _settle_angles(dev: AC, changes: dict[str, Any]) -> None:
        for _ in range(ANGLE_RETRIES):
            missed = [k for k in ANGLE_FIELDS if k in changes and _name(getattr(dev, ENUM_FIELDS[k][0])) != changes[k]]
            if not missed:
                return
            await asyncio.sleep(ANGLE_RETRY_DELAY_S)
            for key in missed:
                attr, enum = ENUM_FIELDS[key]
                setattr(dev, attr, enum[changes[key]])
            await dev.apply()
            await dev.refresh()

    def _publish(self, dev: AC) -> dict[str, Any]:
        if not dev.power_state and store.pref("off_at"):  # desligaram pelo controle: o timer perde o sentido
            store.set_pref("off_at", None)
        self.state, self.read_at = snapshot(dev), time.time()
        return self.state


class Service:
    """Roda um AirCon num loop asyncio próprio e oferece chamadas síncronas às outras threads
    (servidor HTTP e bandeja)."""

    CALL_TIMEOUT_S = 40

    def __init__(self) -> None:
        self.aircon = AirCon()
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._loop.run_forever, name="aircon", daemon=True).start()

    def run(self, coro: Coroutine[Any, Any, Any]) -> Any:
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result(self.CALL_TIMEOUT_S)

    def read(self) -> dict[str, Any]:
        return self.run(self.aircon.read())

    def apply(self, changes: dict[str, Any]) -> dict[str, Any]:
        return self.run(self.aircon.apply(changes))

    def start_timer(self) -> None:
        asyncio.run_coroutine_threadsafe(self.aircon.run_timer(), self._loop)
