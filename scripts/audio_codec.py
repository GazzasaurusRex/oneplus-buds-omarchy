"""Inspect Bluetooth audio and select LHDC v5 for the plugin's current earbuds."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


LHDC_CODEC_PATHS = (
    Path("/usr/lib/spa-0.2/bluez5/libspa-codec-bluez5-lhdc.so"),
    Path("/usr/lib/spa-0.2-lhdc/bluez5/libspa-codec-bluez5-lhdc.so"),
)


def device_token(address, product_id):
    # Match BudsController._find_device_id without exposing raw addresses to QML.
    return hashlib.sha256(f"{address.upper()}:{product_id}".encode()).hexdigest()


def bluetooth_codec(objects, device_id, product_id):
    codecs = set()
    for node in objects:
        if node.get("type") != "PipeWire:Interface:Node":
            continue
        props = node["info"]["props"]
        address = props.get("api.bluez5.address")
        if props.get("media.class") != "Audio/Sink" or not address:
            continue
        if device_token(address, product_id) != device_id:
            continue
        codec = props.get("api.bluez5.codec")
        if not isinstance(codec, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.+-]{0,31}", codec):
            return ""
        codecs.add(codec.upper())
    return codecs.pop() if len(codecs) == 1 else ""


def lhdc_profile(cards, device_id, product_id):
    """Return a matching card and its one available LHDC v5 profile, if any."""
    for card in cards:
        name = card.get("name", "")
        match = re.fullmatch(r"bluez_card\.([0-9A-F]{2}(?:_[0-9A-F]{2}){5})", name, re.I)
        if not match or device_token(match[1].replace("_", ":"), product_id) != device_id:
            continue
        profiles = []
        for key, profile in card.get("profiles", {}).items():
            if (re.fullmatch(r"a2dp-sink(?:[-_][a-zA-Z0-9_.+-]+)?", key)
                    and profile.get("available") in (True, "yes")
                    and (re.search(r"\bLHDC\s*v?\s*5\b", profile.get("description", ""), re.I)
                         or re.fullmatch(r"a2dp-sink[-_]lhdc[-_]v?5", key, re.I))):
                profiles.append(key)
        return name, profiles[0] if len(profiles) == 1 else ""
    return "", ""


def command_json(*args):
    return json.loads(subprocess.check_output(args, stderr=subprocess.DEVNULL, timeout=2))


def probe(device_id, product_id):
    try:
        codec = bluetooth_codec(command_json("pw-dump"), device_id, product_id)
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError, KeyError, TypeError):
        codec = ""

    if codec == "LHDC_V5":
        return {"codec": "LHDC v5", "lhdc": "active"}
    try:
        cards = command_json("pactl", "-f", "json", "list", "cards")
        card, profile = lhdc_profile(cards, device_id, product_id)
        if profile:
            status = "available"
        elif not card:
            status = "no_card"
        elif any(path.is_file() for path in LHDC_CODEC_PATHS):
            status = "no_profile"
        else:
            status = "missing_codec"
    except FileNotFoundError:
        status = "missing_pactl"
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError, TypeError):
        status = "unavailable"
    return {"codec": codec, "lhdc": status}


def select_lhdc(device_id, product_id):
    try:
        cards = command_json("pactl", "-f", "json", "list", "cards")
        card, profile = lhdc_profile(cards, device_id, product_id)
        if not profile:
            return 1
        subprocess.run(["pactl", "set-card-profile", card, profile], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=3, check=True)
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError, TypeError):
        return 1
    return 0


def main(action, device_id, product_id):
    if action == "probe":
        print(json.dumps(probe(device_id, product_id)))
        return 0
    if action == "select-lhdc":
        return select_lhdc(device_id, product_id)
    return 2


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
