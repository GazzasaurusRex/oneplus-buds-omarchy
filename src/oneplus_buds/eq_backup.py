"""Portable backups of one device-declared custom EQ curve."""

import json
import os
import stat
from pathlib import Path

from .models import ControllerSnapshot, EqStatusResult
from .protocol import EqEntry

MAX_BACKUP_BYTES = 16 * 1024


def backup_target(snapshot: ControllerSnapshot, device_id: object,
                  entry_id: object) -> tuple[EqStatusResult, EqEntry]:
    if (not snapshot.session_connected or not snapshot.find_device_id
            or device_id != snapshot.find_device_id or snapshot.eq_status is None):
        raise ValueError("Reconnect the selected earbuds and reload Custom EQ")
    if type(entry_id) is not int:
        raise ValueError("Choose a custom EQ profile")
    status = snapshot.eq_status
    for entry in status.custom_entries:
        if entry.eq_id == entry_id:
            return status, entry
    raise ValueError("The selected custom EQ profile is no longer available")


def _backup_path(path: object) -> Path:
    if not isinstance(path, str) or not path or '\x00' in path:
        raise ValueError("Choose a local EQ backup file")
    result = Path(path)
    if not result.is_absolute() or result.suffix.lower() != '.json':
        raise ValueError("Choose a local .json EQ backup file")
    return result


def write_backup(path: object, status: EqStatusResult, entry: EqEntry) -> None:
    destination = _backup_path(path)
    backup = {
        "format": "oneplus-buds-custom-eq",
        "version": 1,
        "product_id": status.product_id,
        "model": status.model,
        "profile_name": entry.name,
        "frequencies_hz": [band.frequency_hz for band in entry.bands],
        "gains_db": [band.gain_db for band in entry.bands],
    }
    try:
        with destination.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(backup, indent=2) + "\n")
    except FileExistsError:
        raise ValueError("An EQ backup already exists there. Choose a new filename") from None
    except OSError:
        raise ValueError("Could not save the EQ backup") from None


def preview_backup(path: object, status: EqStatusResult, entry: EqEntry) -> dict[str, object]:
    source = _backup_path(path)
    try:
        with os.fdopen(os.open(source, os.O_RDONLY | os.O_NONBLOCK), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("Choose a regular EQ backup file")
            data = stream.read(MAX_BACKUP_BYTES + 1)
    except OSError:
        raise ValueError("Could not open the EQ backup") from None
    if len(data) > MAX_BACKUP_BYTES:
        raise ValueError("The EQ backup is too large")
    try:
        backup = json.loads(data)
    except (ValueError, RecursionError):
        raise ValueError("The EQ backup is not valid JSON") from None
    if (not isinstance(backup, dict) or backup.get("format") != "oneplus-buds-custom-eq"
            or type(backup.get("version")) is not int or backup["version"] != 1):
        raise ValueError("Unsupported custom EQ backup format")
    if backup.get("product_id") != status.product_id:
        raise ValueError("This EQ backup is for a different earbud model")

    frequencies = backup.get("frequencies_hz")
    if (not isinstance(frequencies, list) or any(type(hz) is not int for hz in frequencies)
            or frequencies != [band.frequency_hz for band in entry.bands]):
        raise ValueError("The backup's EQ bands do not match the selected profile")
    gains = backup.get("gains_db")
    if (not isinstance(gains, list) or len(gains) != len(frequencies)
            or any(type(gain) is not int or not entry.min_gain_db <= gain <= entry.max_gain_db
                   for gain in gains)):
        raise ValueError("The backup's gain values do not fit the selected profile")
    step = status.gain_step_db or 1
    if any((gain - entry.min_gain_db) % step for gain in gains):
        raise ValueError("The backup's gain values do not match the supported EQ increments")
    name = backup.get("profile_name")
    return {
        "profile_name": ' '.join(name.split())[:80] if isinstance(name, str) else "",
        "frequencies_hz": frequencies,
        "gains_db": gains,
    }
