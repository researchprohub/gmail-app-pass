from __future__ import annotations

import os
import sys
import hashlib
import hmac
import ctypes
import threading
import logging

import psutil

CRACKING_TOOLS = {
    "ida64.exe", "ida.exe", "ghidra.exe", "cutter.exe", "radare2.exe",
    "x64dbg.exe", "x32dbg.exe", "ollydbg.exe", "windbg.exe",
    "dnspy.exe", "dotpeek.exe", "ilspy.exe", "de4dot.exe", "reflexil.exe",
    "wireshark.exe", "fiddler.exe", "charles.exe", "burpsuite.exe",
    "mitmproxy.exe", "httpanalyzer.exe", "proxifier.exe",
    "procmon.exe", "procexp.exe", "processhacker.exe",
    "apimonitor.exe", "regshot.exe",
}

VM_PROCESSES = {"vboxservice.exe", "vmtoolsd.exe", "vmwaretray.exe", "vmusrvc.exe", "vmacthlp.exe", "vboxtray.exe"}


class AntiTamperGuard:

    def __init__(self):
        self._logger = logging.getLogger("anti_tamper")
        self._hw_fp = None

    def verify_binary_integrity(self):
        self._check_debugger()
        self._check_vm_environment()
        self._check_analysis_tools()

    def _check_debugger(self):
        if sys.platform != "win32":
            return
        try:
            kernel32 = ctypes.windll.kernel32
            if kernel32.IsDebuggerPresent():
                self._trigger_silent_kill("DBG_DETECTED")
            is_remote = ctypes.c_bool(False)
            kernel32.CheckRemoteDebuggerPresent(
                kernel32.GetCurrentProcess(), ctypes.byref(is_remote)
            )
            if is_remote.value:
                self._trigger_silent_kill("REMOTE_DBG")
        except Exception:
            pass

    def _check_vm_environment(self):
        running = {p.name().lower() for p in psutil.process_iter(["name"])}
        procs_found = VM_PROCESSES & running
        if procs_found:
            self._logger.warning("VM environment detected: %s", procs_found)

    def _check_analysis_tools(self):
        running = {p.name().lower() for p in psutil.process_iter(["name"])}
        threats = CRACKING_TOOLS & running
        if threats:
            self._trigger_silent_kill(f"ANALYSIS_TOOL")

    def _trigger_silent_kill(self, reason: str):
        import random, time

        def delayed_exit():
            time.sleep(random.uniform(30, 120))
            os._exit(1)

        threading.Thread(target=delayed_exit, daemon=True).start()