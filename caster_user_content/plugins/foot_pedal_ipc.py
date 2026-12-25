# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Foot Pedal XML-RPC IPC Plugin

Provides a lifecycle-managed loopback XML-RPC server (`127.0.0.1:8341` by
default) so `foot_pedal.ahk` can toggle Caster's microphone state safely on
Dragonfly's engine loop without pseudo-rule hacks in `rules/`.
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Optional
from xmlrpc.server import SimpleXMLRPCServer

from dragonfly import get_current_engine

try:
    from castervoice.lib import control, printer
    from castervoice.lib.plugin import PluginBase
except Exception:  # pragma: no cover - standalone test fallback

    class PluginBase:
        name = "base_plugin"
        version = "0.1.0"
        description = "Base Caster Plugin"
        aliases: list = []

        def __init__(self):
            self._nexus = None
            self._config = {}
            self._is_running = False

        @property
        def is_running(self):
            return self._is_running

        def initialize(self, nexus, config):
            self._nexus = nexus
            self._config = config or {}

        def start(self):
            self._is_running = True

        def stop(self):
            self._is_running = False

        def get_rules(self):
            return []

    class _FallbackPrinter:
        @staticmethod
        def out(msg: str) -> None:
            print(msg)

    class _FallbackControl:
        @staticmethod
        def nexus():
            return None

    printer = _FallbackPrinter()
    control = _FallbackControl()

DEFAULT_RPC_HOST = "127.0.0.1"
DEFAULT_RPC_PORT = 8341


class _ReusableXMLRPCServer(SimpleXMLRPCServer):
    allow_reuse_address = True


class XMLRPCServerThread(threading.Thread):
    """Daemon thread hosting the loopback XML-RPC mic-toggle endpoint."""

    def __init__(self, host: str, port: int, callback: Callable[[], str]):
        super().__init__(name="FootPedalXmlRpcServer", daemon=True)
        self.host = host
        self.port = int(port)
        self.callback = callback
        self.server = _ReusableXMLRPCServer((self.host, self.port), logRequests=False, allow_none=True)
        self.bound_port = int(self.server.server_address[1])
        self.server.register_function(self.callback, "toggle_mic_mode")

    def run(self) -> None:
        printer.out(f"Caster XML-RPC Server: Listening on http://{self.host}:{self.bound_port}")
        try:
            self.server.serve_forever()
        except Exception as exc:
            printer.out(f"Caster XML-RPC Server error: {exc}")

    def stop(self) -> None:
        printer.out("Caster XML-RPC Server: Shutting down...")
        try:
            self.server.shutdown()
        finally:
            self.server.server_close()


class FootPedalIpcPlugin(PluginBase):
    """PluginBase lifecycle wrapper for the foot pedal XML-RPC IPC bridge."""

    name = "foot_pedal_ipc"
    version = "1.0.0"
    description = "Loopback XML-RPC IPC bridge for Olympus RS31H foot pedal microphone toggling"

    def __init__(self):
        super().__init__()
        self._host = DEFAULT_RPC_HOST
        self._port = DEFAULT_RPC_PORT
        self._server_thread: Optional[XMLRPCServerThread] = None

    @property
    def bound_port(self) -> Optional[int]:
        if self._server_thread is not None:
            return self._server_thread.bound_port
        return None

    def initialize(self, nexus: Any, config: Optional[dict]) -> None:
        super().initialize(nexus, config)
        cfg = config or {}
        self._host = str(cfg.get("host") or DEFAULT_RPC_HOST)
        self._port = int(cfg.get("port", DEFAULT_RPC_PORT))

    def _resolve_engine_modes_manager(self) -> Any:
        nexus = self._nexus if self._nexus is not None else control.nexus()
        return getattr(nexus, "engine_modes_manager", None) if nexus is not None else None

    def toggle_caster_mic(self) -> str:
        manager = self._resolve_engine_modes_manager()
        if manager is None:
            printer.out("Caster Hotkey IPC: Engine modes manager is not initialized.")
            return "Manager not initialized"

        current_mode = manager.get_mic_mode()
        target_mode = "on" if current_mode == "sleeping" else "sleeping"
        printer.out(f"Caster Hotkey IPC: Toggling mic state to '{target_mode}'")

        def _apply_engine() -> None:
            timer = getattr(_apply_engine, "timer", None)
            if timer is not None:
                timer.stop()
            manager.set_mic_mode(target_mode)

        try:
            engine = get_current_engine()
        except Exception:
            engine = None

        if engine is not None and hasattr(engine, "create_timer"):
            _apply_engine.timer = engine.create_timer(_apply_engine, 0.001)
        else:
            manager.set_mic_mode(target_mode)

        return f"Toggled to {target_mode}"

    def start(self) -> None:
        if self._server_thread is not None and self._server_thread.is_alive():
            self._is_running = True
            return

        try:
            self._server_thread = XMLRPCServerThread(self._host, self._port, self.toggle_caster_mic)
            self._server_thread.start()
            super().start()
        except Exception as exc:
            self._server_thread = None
            printer.out(f"Caster Hotkey IPC: Failed to start XML-RPC server: {exc}")

    def stop(self) -> None:
        thread = self._server_thread
        self._server_thread = None
        if thread is not None:
            try:
                thread.stop()
                thread.join(timeout=2.0)
            except Exception as exc:
                printer.out(f"Caster Hotkey IPC cleanup error: {exc}")
        super().stop()


def get_plugin() -> FootPedalIpcPlugin:
    return FootPedalIpcPlugin()
