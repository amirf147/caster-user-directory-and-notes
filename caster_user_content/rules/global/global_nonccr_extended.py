"""
Global Nonccr Extended Module

Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: Apache-2.0
"""

from dragonfly import (
    MappingRule,
    Pause,
    Function,
    Dictation,
    Mimic,
    Mouse,
    Repeat,
    IntegerRef,
    ShortIntegerRef,
    Choice,
    DictListRef,
    RunCommand,
)
from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.actions import Key, Text
from castervoice.lib.merge.state.short import R
from castervoice.lib import navigation
from castervoice.rules.core.navigation_rules import navigation_support
from datetime import datetime, timedelta
import subprocess

from caster_user_content.environment_variables import (
    GCAL_NOTIFIER_EXE,
    GMAIL_READER_EXE,
    READBACK_EXE,
    CHROME_DEBUG_BAT,
)
from caster_user_content.resources import resource_registry
from caster_user_content.util.display_scaling import (
    set_display_scale,
    scale_up,
    scale_down,
    scale_bed,
    scale_default,
)
from caster_user_content.util.text import type_clipboard


def _generate_number_list(n1, n2, n3, n4, n5, n6, n7, n8, n9, n10):
    numbers = [n1, n2, n3, n4, n5, n6, n7, n8, n9, n10]
    numbers = [str(value) for value in numbers if value is not None]
    list_str = "[" + ", ".join(numbers) + "]"
    Text(list_str).execute()


def _window_split(direction="right", n=1):
    opposite_map = {"right": "left", "left": "right", "up": "down", "down": "up"}
    opposite = opposite_map.get(direction, "left" if direction == "right" else "right")

    if 1 <= n <= 9:
        taskbar_key = f"w-{n}/50"
    elif n == 10:
        taskbar_key = "w-0/50"
    else:
        taskbar_key = f"w-t/30, home, right:{n - 1}, enter/50"

    # Sequence:
    # 1. Snap active window to direction (e.g. right) with delay
    # 2. Hit escape to dismiss Snap Assist overlay
    # 3. Focus 2nd window from taskbar position n
    # 4. Snap 2nd window to opposite direction (e.g. left), twice to ensure snapping if maximized
    # 5. Hit escape
    # 6. Alt-Tab back to original window
    sequence = f"w-{direction}/50, escape/30, {taskbar_key}, w-{opposite}/30, w-{opposite}/50, escape/30, a-tab/50"
    Key(sequence).execute()


def _launch_google_calendar():
    print(f"[Caster] Launching Google Calendar UI: {GCAL_NOTIFIER_EXE} --ui")
    subprocess.Popen([GCAL_NOTIFIER_EXE, "--ui"])


def _launch_gmail():
    print(f"[Caster] Launching Gmail Reader UI: {GMAIL_READER_EXE}")
    subprocess.Popen([GMAIL_READER_EXE])


def _readback_clipboard():
    print(f"[Caster] Narrating clipboard via ReadBack: {READBACK_EXE} --clip")
    subprocess.Popen([READBACK_EXE, "--clip"])


def _readback_turbo():
    print(f"[Caster] Turbo narrating clipboard via ReadBack: {READBACK_EXE} --clip --turbo")
    subprocess.Popen([READBACK_EXE, "--clip", "--turbo"])


def _readback_stop():
    print(f"[Caster] Stopping ReadBack narration: {READBACK_EXE} --stop")
    subprocess.Popen([READBACK_EXE, "--stop"])


def _launch_chrome_debug():
    print(f"[Caster] Launching Chrome debug: {CHROME_DEBUG_BAT}")
    subprocess.Popen([CHROME_DEBUG_BAT], shell=True)


class GlobalNonCCRExtendedRule(MappingRule):
    pronunciation = "global extended"
    mapping = {
        # In Reading View with PowerPoint + text editor split windowed, these commands alt-tab to PowerPoint,
        # change slide, then return to the editor. TODO: refine with targeted app switching.
        "slide next": R(Key("a-tab") + Pause("30") + Key("down/30, a-tab")),
        "slide previous": R(Key("a-tab") + Pause("30") + Key("up/30, a-tab")),
        # Text insertion command - works in any text field
        "texter <text>": R(Text("%(text)s")),
        "texter clipboard": Function(type_clipboard),
        # Windows key querying
        "win key <query>": R(Key("win") + Pause("30") + Text("%(query)s", pause=0.0)),
        # Quick Settings menu - Windows 11
        "toggle night [mode]": R(Key("w-a/100, down/30:2, enter/30, escape")),
        "brightness zero": R(Key("w-a/100, tab/20:4, home, escape")),
        "brightness fifty": R(Key("w-a/100, tab/20:4, home, right:50, escape")),
        "brightness twenty five": R(Key("w-a/100, tab/20:4, home, right:25, escape")),
        "brightness (max | one hundred)": R(Key("w-a/100, tab/20:4, end, escape")),
        "brightness dialog": R(Key("w-a/100, tab/20:4")),
        "toggle bed": R(Mimic("toggle night") + Pause("100") + Mimic("brightness zero")),
        "toggle day": R(Mimic("toggle night") + Pause("100") + Mimic("brightness one hundred")),
        # Display Scaling commands (programmatic Win32 DisplayConfig)
        "scale <scale_percent>": Function(set_display_scale),
        "scale (up | larger)": Function(scale_up),
        "scale (down | smaller)": Function(scale_down),
        "scale bed": Function(scale_bed),
        "scale (day | normal | default)": Function(scale_default),
        "show tray calendar": R(Key("w-b, up:2, enter")),
        "show [google] calendar": Function(_launch_google_calendar),
        "show (gmail | g mail)": Function(_launch_gmail),
        "read [back] clipboard": Function(_readback_clipboard),
        "turbo read [clipboard]": Function(_readback_turbo),
        "stop (reading | read back)": Function(_readback_stop),
        "(launch | start) chrome debug": Function(_launch_chrome_debug),
        "show sounds": R(RunCommand("rundll32.exe shell32.dll,Control_RunDLL mmsys.cpl")),
        "show network connections":  # Opens the Windows Network Connections utility via run dialog
        R(Key("w-r/50") + Text("ncpa.cpl") + Key("enter")),
        "show m s info":  # Opens the Microsoft Information utility via run dialog
        R(Key("w-r/50") + Text("msinfo32.exe") + Key("enter")),
        "show device manager":  # Opens the Device Manager utility via run dialog
        R(Key("w-r/50") + Text("devmgmt.msc") + Key("enter")),
        "show m s config":  # Opens the Microsoft Configuration utility via run dialog
        R(Key("w-r/50") + Text("msconfig") + Key("enter")),
        "show display settings":  # Opens the Display Settings utility via run dialog
        R(Key("w-r/50") + Text("ms-settings:display") + Key("enter")),
        "show add remove programs":  # Opens Apps & Features (Add/Remove Programs) in Windows 11
        R(Key("w-r/50") + Text("ms-settings:appsfeatures") + Key("enter")),
        "begin dictation":  # Activate windows dictation mode and sleeps caster windows
        R(Key("w-h") + Mimic("caster sleep")),
        # Hunt and Peck activation
        "[show] hints": R(Key("a-semicolon")),
        "snipping tool": R(Key("ws-s")),
        "full screenshot": R(Key("ws-s") + Pause("160") + Key("tab/3, right:3, enter")),
        "window screenshot": R(Key("ws-s") + Pause("160") + Key("tab/3, right:2, enter")),
        # Window Manipulation
        "window move": R(Key("a-space/5, m")),
        "window middle": R(
            Key("a-space/5, m")
            + Mimic("squat")
            + Pause("30")
            + Mimic("curse", "left", "three seventy five")
            + Pause("50")
            + Mimic("bench")
        ),
        "window resize right": R(Key("a-space/5, s/3, right")),
        "window resize left": R(Key("a-space/5, s/3, left")),
        "window resize up": R(Key("a-space/5, s/3, up")),
        "window resize down": R(Key("a-space/5, s/3, down")),
        "window split [<direction>] [with] <n>": R(Function(_window_split)),
        "focus taskbar": R(Key("w-t")),
        "unpin [first] taskbar [item]": R(Key("w-t/50, home/30, apps/50, down/30, enter/30")),
        # Placing mouse cursor in one of 4 quadrants on the screen
        "zone one": R(Mouse("[500, 262]")),
        "zone two": R(Mouse("[1500, 262]")),
        "zone three": R(Mouse("[500, 800]")),
        "zone four": R(Mouse("[1500, 800]")),
        "zone five": R(Mouse("[950, 500]")),
        "zone six": R(Mouse("[2351, 1525]")),
        "zone seven": R(Mouse("[2906, 1567]")),
        # TODO: Make this work
        # "pool": R(Function(navigation.wheel_scroll, direction="down", nnavi500=9)),
        # "cool": R(Function(navigation.wheel_scroll, direction="up", nnavi500=9)),
        # Moving mouse cursor and then scrolling in one utterance
        # "zone one scree <direction> [<nnavi500>]":
        #     R(Mouse("[500, 262]") + Pause("30") + Function(navigation.wheel_scroll)),
        # "zone two scree <direction> [<nnavi500>]":
        #     R(Mouse("[1500, 262]") + Pause("30") + Function(navigation.wheel_scroll)),
        # "zone six scree <direction> [<nnavi500>]":
        #     R(Mouse("[2351, 1525]") + Pause("30") + Function(navigation.wheel_scroll)),
        # "zone seven scree <direction> [<nnavi500>]":
        #     R(Mouse("[2906, 1567]") + Pause("30") + Function(navigation.wheel_scroll)),
        # Mirroring a window to all workspaces
        "mirror space window":  # Secondary monitor
        R(Key("w-tab/150, tab/30:3, s-f10/40, down/40, down/2, down/2, enter, escape")),
        "mirror window":  # Primary monitor
        R(Key("w-tab/150, s-f10/40, down/40, down:2, enter, escape")),
        # Doesn't work, investigate later
        # "mirror hud": # Multi-step command for caster status window
        #     R(Mimic("monitor left") + Pause("200") + Mimic("window left") + Pause("200") + Mimic("mirror space window")),
        # Combining the previous two words into one word
        "last join": R(Key("c-left, backspace, c-right")),
        # LLM Chatbot prompts
        "grammar check clipboard": R(Text("How is the grammar here: ") + Key("c-v")),
        "width adjust": R(
            Text(
                "I want to be able to copy and paste this into a cell in a \
spreadsheet. Can you make the following text 40 characters \
wide and put it into a code pen so it is easy for me to \
copy and paste it: "
            )
            + Key("c-v")
        ),
        "fancy zones": R(Key("ws-`")),
        "fancy <n0>": R(Key("wca-%(n0)d")),
        # For Libre Office Writer because apparently this dialog is not recognized as being
        # in the same context as the Writer rule context
        "apply page margins": R(
            Text("0.35")
            + Key("tab")
            + Text("0.1")
            + Key("tab")
            + Text("0.1")
            + Key("tab")
            + Text("0.1")
            + Key("enter, left, enter")
        ),
        # Triple click actions
        "bling [<nnavi500>]":  # Copies the line under the mouse cursor
        R(Mouse("left") + Mouse("left") + Mouse("left") + Function(navigation.stoosh_keep_clipboard)),
        "cling":  # Cuts the line under the mouse cursor
        R(Mouse("left") * Repeat(3) + Key("c-x")),
        # Double click actions
        "slacks [<n_off_by_one>]":  # Cuts the word under the mouse cursor and n words after that
        R(Mouse("left") * Repeat(2) + Key("cs-right:%(n_off_by_one)d/30") + Key("c-x")),
        "slubs [<n_off_by_one>]":  # Selects the word under the mouse cursor and n words after that
        R(Mouse("left") * Repeat(2) + Key("cs-right:%(n_off_by_one)d/30")),
        "garbs [<n_off_by_one>]":  # Copies the word under the mouse cursor and n words after that
        R(Mouse("left:2") + Key("cs-right:%(n_off_by_one)d/30") + Key("c-c")),
        # Date Insertion
        "insert date": R(Text(datetime.now().strftime("%d-%m-%Y"))),
        "insert future date": R(Text((datetime.now() + timedelta(days=21)).strftime("%d-%m-%Y"))),
        "bring oh <program>": R(Key("win/30") + Text("%(program)s", pause=0.0) + Pause("30") + Key("enter")),
        "start screen copy": R(
            # After pressing alt-tab they pause needs to be separate otherwise it keeps the key combination pressed down
            Key("w-r/30")
            + Text(f'"{resource_registry.get_path("screen copy", default="")}/scrcpy"', pause=0.0)
            + Key("enter/150, a-tab")
            + Pause("50")
            + Key("ws-right/50, w-right:3, a-tab")
        ),
        "kil enable via cam": R(
            Key("w-r/30")
            + Text(resource_registry.get_command("kill enable via cam", default=""), pause=0.0)
            + Key("enter")
        ),
        "restart explorer": R(
            Key("w-r/30")
            + Text(resource_registry.get_command("restart explorer", default=""), pause=0.0)
            + Key("enter")
        ),
        "position restore": R(
            Key("w-r/30")
            + Text(resource_registry.get_command("restore window positions", default=""), pause=0.0)
            + Key("enter")
        ),
        "position retain": R(
            Key("w-r/30")
            + Text(resource_registry.get_command("save window positions", default=""), pause=0.0)
            + Key("enter")
        ),
        "position list": R(
            Key("w-r/30")
            + Text(resource_registry.get_command("list window positions", default=""), pause=0.0)
            + Key("enter")
        ),
        "computer lock screen":  # Locks the computer via the start menu power button
        R(Key("win/50, tab/30:3/30, right/30, enter/30, enter")),
        # Python Programming
        "list gen [<n1>] [<n2>] [<n3>] [<n4>] [<n5>] [<n6>] [<n7>] [<n8>] [<n9>] [<n10>]": Function(
            _generate_number_list
        ),
        "nice print": R(Text("print(, end='\\n\\n')") + Key("left:13")),
        "pan loke": R(Text("df.iloc[]") + Key("left:1")),  # Pandas data frame indexing
    }

    extras = [
        DictListRef("text", resource_registry.dict_list("insertable_text", owner="GlobalNonCCRExtendedRule")),
        Dictation("prompt"),
        IntegerRef("n", 1, 20),
        IntegerRef("n0", 0, 10),
        DictListRef("program", resource_registry.dict_list("programs", owner="GlobalNonCCRExtendedRule")),
        Choice(
            "n_off_by_one",
            {
                "one": 0,
                "two": 1,
                "three": 2,
                "four": 3,
                "five": 4,
                "six": 5,
                "seven": 6,
                "eight": 7,
                "nine": 8,
                "ten": 9,
                "eleven": 10,
                "twelve": 11,
                "thirteen": 12,
                "fourteen": 13,
                "fifteen": 14,
                "sixteen": 15,
                "seventeen": 16,
                "eighteen": 17,
                "nineteen": 18,
                "twenty": 19,
            },
        ),
        navigation_support.get_direction_choice("direction"),
        ShortIntegerRef("nnavi500", 1, 500),
        IntegerRef("n1", 0, 512),
        IntegerRef("n2", 0, 512),
        IntegerRef("n3", 0, 512),
        IntegerRef("n4", 0, 512),
        IntegerRef("n5", 0, 512),
        IntegerRef("n6", 0, 512),
        IntegerRef("n7", 0, 512),
        IntegerRef("n8", 0, 512),
        IntegerRef("n9", 0, 512),
        IntegerRef("n10", 0, 512),
        Dictation("query"),
        Choice(
            "scale_percent",
            {
                "one hundred": 100,
                "hundred": 100,
                "one twenty five": 125,
                "one fifty": 150,
                "one seventy five": 175,
                "two hundred": 200,
                "two twenty five": 225,
                "two fifty": 250,
                "three hundred": 300,
            },
        ),
    ]
    defaults = {
        "n": 1,
        "n0": 0,
        "direction": "right",
        "nnavi500": 1,
        "n_off_by_one": 0,
        "n1": None,
        "n2": None,
        "n3": None,
        "n4": None,
        "n5": None,
        "n6": None,
        "n7": None,
        "n8": None,
        "n9": None,
        "n10": None,
        "query": "",
    }


def get_rule():
    details = RuleDetails(name="Global Non CCR Extended")
    return GlobalNonCCRExtendedRule, details
