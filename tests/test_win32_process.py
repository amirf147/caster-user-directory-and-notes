# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Unit Tests for Typed 64-Bit-Safe Win32 Process & Window Helpers
"""

import ctypes
from ctypes import wintypes
import os
import sys
import unittest
from unittest.mock import patch

from caster_user_content.util import win32_process


class TestWin32ProcessPrototypes(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "Windows-only ctypes prototypes")
    def test_private_dll_prototypes_are_64bit_safe(self):
        self.assertIsNotNone(win32_process._user32)
        self.assertIsNotNone(win32_process._kernel32)
        self.assertIsNotNone(win32_process._ntdll)

        # Verify pointer/handle return types are explicitly declared rather than default c_int.
        self.assertIs(win32_process._user32.GetForegroundWindow.restype, wintypes.HWND)
        self.assertIs(win32_process._user32.FindWindowW.restype, wintypes.HWND)
        self.assertIs(win32_process._kernel32.OpenProcess.restype, wintypes.HANDLE)
        self.assertIs(win32_process._kernel32.CreateToolhelp32Snapshot.restype, wintypes.HANDLE)
        self.assertIs(win32_process._ntdll.NtQueryInformationProcess.restype, ctypes.c_long)

        # Private WinDLL instances must not be the global ctypes.windll singletons.
        self.assertIsNot(win32_process._kernel32, ctypes.windll.kernel32)
        self.assertIsNot(win32_process._user32, ctypes.windll.user32)

    @unittest.skipUnless(sys.platform == "win32", "Windows-only process lookup")
    def test_get_current_process_exe_path(self):
        exe_path = win32_process.get_process_exe_path(os.getpid())
        self.assertTrue(exe_path)
        self.assertTrue(os.path.basename(exe_path).lower().startswith("python"))

    def test_zero_and_none_inputs_fail_safely(self):
        self.assertIsNone(win32_process.get_window_pid(0))
        self.assertIsNone(win32_process.get_window_pid(None))
        self.assertEqual(win32_process.get_window_title(0), "")
        self.assertEqual(win32_process.get_process_exe_path(0), "")
        self.assertEqual(win32_process.get_window_exe_name(0), "")
        self.assertEqual(win32_process.get_descendant_processes(0), [])
        self.assertIsNone(win32_process.read_process_peb_cwd(0))

    def test_get_descendant_processes_handles_invalid_snapshot(self):
        with patch.object(win32_process, "_kernel32") as mock_k32:
            mock_k32.CreateToolhelp32Snapshot.return_value = win32_process.INVALID_HANDLE_VALUE
            self.assertEqual(win32_process.get_descendant_processes(1234), [])
            mock_k32.CloseHandle.assert_not_called()


if __name__ == "__main__":
    unittest.main()
