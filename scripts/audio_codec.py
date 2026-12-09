"""Read the PipeWire codec for the sink matching a local controller device token."""

import hashlib
import json
import re
import subprocess
import sys


def bluetooth_codec(objects, device_id, product_id):
    codecs = set()
    for node in objects:
        if node.get("type") != "PipeWire:Interface:Node":
            continue
        props = node["info"]["props"]
        address = props.get("api.bluez5.address")
        if props.get("media.class") != "Audio/Sink" or not address:
            continue
        # Match BudsController._find_device_id without passing raw Bluetooth addresses.
        token = hashlib.sha256(f"{address.upper()}:{product_id}".encode()).hexdigest()
        if token != device_id:
            continue
        codec = props.get("api.bluez5.codec")
        if not isinstance(codec, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.+-]{0,31}", codec):
            return ""
        codecs.add(codec.upper())
    return codecs.pop() if len(codecs) == 1 else ""


def main(device_id, product_id):
    try:
        dump = subprocess.check_output(["pw-dump"], stderr=subprocess.DEVNULL, timeout=2)
        codec = bluetooth_codec(json.loads(dump), device_id, product_id)
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError, KeyError, TypeError):
        return
    if codec:
        print(codec)


if __name__ == "__main__":
    main(*sys.argv[1:])
