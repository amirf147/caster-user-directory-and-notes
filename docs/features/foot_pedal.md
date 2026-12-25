[ 🏠 Docs Home ](../README.md) › [ 📁 Features ](../README.md#features) › **Olympus RS31H Foot Pedal Control & XML-RPC IPC ...**

---

# Olympus RS31H Foot Pedal Control & XML-RPC IPC Bridge

[foot_pedal.ahk](../../foot_pedal.ahk) provides advanced control for the Olympus RS31H USB foot pedal, paired with a lifecycle-managed Python XML-RPC `PluginBase` plugin ([foot_pedal_ipc.py](../../caster_user_content/plugins/foot_pedal_ipc.py)) for thread-safe, hands-free Caster microphone toggling.

It solves common hardware issues like button "bouncing" and key repetition by implementing a robust debouncing and polling state machine to distinguish between tap, hold, long-press, and multi-pedal chord combinations.

---

## Architecture & How It Works

Instead of simulating global key combinations that could conflict with active application shortcuts or drop key events, Caster microphone toggling is handled through a local **XML-RPC client-server bridge** running on loopback (`127.0.0.1`).

```mermaid
graph TD
    A[Foot Pedal Script / AHK v2] -- HTTP POST XML-RPC --> B[Python XML-RPC Server]
    B -- Dragonfly Engine Timer Callback --> C[Caster Nexus Engine Modes Manager]
    C -- Toggle State --> D[Microphone ON / SLEEPING]
```

### 1. Python XML-RPC Plugin ([foot_pedal_ipc.py](../../caster_user_content/plugins/foot_pedal_ipc.py))
Located in [foot_pedal_ipc.py](../../caster_user_content/plugins/foot_pedal_ipc.py) and enabled via `foot_pedal_ipc = true` under `[plugins]` in `settings/settings.toml`.

* Discovered and lifecycle-managed (`initialize`, `start`, `stop`) by Caster's `PluginManager`.
* Runs a daemon `SimpleXMLRPCServer` thread (`allow_reuse_address = True`) listening on `127.0.0.1:8341` (configurable via `[plugins.foot_pedal_ipc]` `host` and `port`).
* Exposes the RPC method `toggle_mic_mode`.
* **Thread Safety**: When invoked, the plugin schedules a callback on Dragonfly's main execution loop using `engine.create_timer(..., 0.001)`. This ensures safe state transitions when toggling Caster Nexus between `on` and `sleeping`.
* **Shutdown & Reload Safety**: `FootPedalIpcPlugin.stop()` cleanly shuts down and closes the socket server during Caster teardown or plugin reload.

### 2. AutoHotkey v2 Client Integration ([foot_pedal.ahk](../../foot_pedal.ahk))
Located in [foot_pedal.ahk](../../foot_pedal.ahk).

* Intercepts `F13` - `F16` hardware key inputs sent by the foot pedal.
* Under a short tap on **Left Pedal (`F13`)**, `toggleCaster()` dispatches a synchronous XML-RPC `POST` request to `http://127.0.0.1:8341/`.
* Displays non-intrusive mouse-cursor tooltips for visual status cues (e.g., `🎤 Caster Toggle Sent` or `❌ Caster Toggle Failed`).

---

## Hardware Requirements & Setup

* **AutoHotkey v2.0** or newer.
* **Olympus RS31H USB Foot Pedal** (or any pedal configured to send `F13` - `F16` keypresses).
  * *Note*: Programming keys beyond `F12` on the RS31H requires editing its XML configuration file using Olympus utility tools.
* **Enable ViaCam** configured with the cursor control toggle hotkey (default: `F11`).

---

## Pedal Mappings & Smart Features

The script maps the pedal buttons (`F13` - `F16`) to the following actions:

* **Right Pedal (`F15`): Smart Left Click**
  * **Short Tap (First Time):** Sends `F11` to enable ViaCam head-tracking.
  * **Short Tap (Subsequent):** Sends a standard **Left Mouse Click** (`LButton`).
  * **Press and Hold:** Initiates a **Left Mouse Drag** (`LButton down`). Releasing the pedal drops the selection (`LButton up`).

* **Left Pedal (`F13`) + Right Pedal (`F15`) Combination: Right Mouse Click**
  * **Hold `F13` + Press `F15`:** Sends a **Right Mouse Click** (`RButton`). Suppresses individual pedal actions (mic toggle and left click).

* **Middle Pedal (`F14`): Scroll Down**
  * **Short Tap:** Scrolls down one notch (`WheelDown`).
  * **Press and Hold:** Continuous downward scrolling until released.

* **Top Pedal (`F16`): Scroll Up**
  * **Short Tap:** Scrolls up one notch (`WheelUp`).
  * **Press and Hold:** Continuous upward scrolling until released.

* **Left Pedal (`F13`): Caster Microphone Toggle & Reset**
  * **Short Tap:** Toggles Caster's microphone state between `active` and `sleeping` via the XML-RPC IPC bridge.
  * **Long Press (500 ms):** Resets the Right Pedal (`F15`) state back to sending `F11` on its next tap, and fires an `F11` hotkey immediately.

---

## Configuration

All timing thresholds and network endpoints can be customized in their respective files:

### AutoHotkey v2 ([foot_pedal.ahk](../../foot_pedal.ahk))
* `F15_HoldDelay`: Hold duration in ms before mouse drag starts (default: `200` ms).
* `F13_HoldDelay`: Long-press duration in ms for Left Pedal reset (default: `500` ms).
* `Scroll_HoldDelay`: Hold duration in ms before continuous scrolling starts (default: `250` ms).
* `Scroll_RepeatRate`: Interval in ms between scroll steps during a hold (default: `50` ms).

### Python XML-RPC Plugin ([foot_pedal_ipc.py](../../caster_user_content/plugins/foot_pedal_ipc.py))
* `DEFAULT_RPC_HOST` / `host`: Default loopback host `127.0.0.1`.
* `DEFAULT_RPC_PORT` / `port`: Default port `8341`.
