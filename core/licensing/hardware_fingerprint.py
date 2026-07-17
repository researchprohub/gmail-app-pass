from __future__ import annotations

import hashlib
import platform
import subprocess
import uuid
from typing import Optional


class HardwareFingerprint:
    """Generates a stable hardware ID from multiple sources."""

    def generate(self) -> str:
        components = [
            self._get_cpu_id(),
            self._get_motherboard_serial(),
            self._get_volume_serial(),
            self._get_bios_uuid(),
            self._get_mac_address(),
        ]
        valid = [c for c in components if c and len(c) > 3]
        if len(valid) < 2:
            fallback = hashlib.sha256(f"{platform.node()}:{uuid.getnode()}".encode()).hexdigest()
            return fallback[:48]
        combined = "|".join(sorted(valid))
        return hashlib.sha256(combined.encode()).hexdigest()[:48]

    def _wmic(self, target: str, field: str) -> Optional[str]:
        try:
            result = subprocess.check_output(
                f"powershell -c \"(Get-WmiObject -Class Win32_{target}).{field}\"",
                shell=True, timeout=5
            ).decode().strip()
            return result if result and result.lower() not in ("none", "to be filled by o.e.m.", "0", "") else None
        except Exception:
            return None

    def _get_cpu_id(self) -> Optional[str]:
        try:
            result = subprocess.check_output(
                "powershell -c \"(Get-WmiObject -Class Win32_Processor).ProcessorId\"",
                shell=True, timeout=5
            ).decode().strip()
            return result if result and result.lower() != "none" else None
        except Exception:
            return None

    def _get_motherboard_serial(self) -> Optional[str]:
        try:
            result = subprocess.check_output(
                "powershell -c \"(Get-WmiObject -Class Win32_BaseBoard).SerialNumber\"",
                shell=True, timeout=5
            ).decode().strip()
            bad = {"None", "To be filled by O.E.M.", "0", ""}
            return result if result not in bad else None
        except Exception:
            return None

    def _get_volume_serial(self) -> Optional[str]:
        try:
            result = subprocess.check_output("vol C:", shell=True, timeout=5).decode()
            for line in result.splitlines():
                if "Serial Number" in line:
                    return line.split("is")[-1].strip().replace("-", "")
        except Exception:
            return None

    def _get_bios_uuid(self) -> Optional[str]:
        try:
            result = subprocess.check_output(
                "powershell -c \"(Get-WmiObject -Class Win32_ComputerSystemProduct).UUID\"",
                shell=True, timeout=5
            ).decode().strip()
            bad = {"FFFFFFFF-FFFF-FFFF-FFFF-FFFFFFFFFFFF", "00000000-0000-0000-0000-000000000000"}
            return result if result not in bad else None
        except Exception:
            return None

    def _get_mac_address(self) -> Optional[str]:
        mac = ":".join(
            f"{(uuid.getnode() >> e) & 0xff:02x}"
            for e in range(0, 48, 8)[::-1]
        )
        bad = {"00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff"}
        return mac.replace(":", "") if mac not in bad else None