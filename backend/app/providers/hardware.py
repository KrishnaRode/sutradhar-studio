"""Hardware profiling — pick a model tier that fits available memory."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class HardwareProfile:
    total_ram_gb: float
    profile: str  # constrained | standard | comfortable | workstation
    suggested_tier: str
    warning: str = ""


def detect_hardware() -> HardwareProfile:
    total_gb = _total_ram_gb()
    if total_gb <= 8:
        return HardwareProfile(total_gb, "constrained", "3-4B (e.g. llama3.2:3b)",
                               "Limited RAM — prefer small models; large models may fail to load.")
    if total_gb <= 16:
        return HardwareProfile(total_gb, "standard", "7-8B (e.g. qwen3:8b / qwen2.5:7b-instruct)")
    if total_gb <= 24:
        return HardwareProfile(total_gb, "comfortable", "14B (e.g. qwen3:14b)")
    return HardwareProfile(total_gb, "workstation", "30B (e.g. qwen3:30b, optional)")


def fits_in_memory(model_size_bytes: int, profile: HardwareProfile) -> tuple[bool, str]:
    """Rough guard: model should leave headroom for the OS + app."""
    model_gb = model_size_bytes / (1024**3)
    usable = profile.total_ram_gb * 0.7
    if model_gb > usable:
        return False, (
            f"This model needs ~{model_gb:.1f} GB but only ~{usable:.1f} GB is comfortably "
            f"available. It may swap or fail to load."
        )
    return True, ""


def _total_ram_gb() -> float:
    try:
        import psutil

        return round(psutil.virtual_memory().total / (1024**3), 1)
    except Exception:  # noqa: BLE001
        import os

        try:
            return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / (1024**3), 1)
        except Exception:  # noqa: BLE001
            return 16.0
