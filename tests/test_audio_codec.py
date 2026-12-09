import hashlib
import unittest

from scripts.audio_codec import bluetooth_codec


class AudioCodecTests(unittest.TestCase):
    def test_selects_only_matching_sink_and_follows_codec_changes(self):
        address = "E4:98:E0:4C:54:28"
        product_id = "test"
        token = hashlib.sha256(f"{address}:{product_id}".encode()).hexdigest()

        def node(media_class, mac, codec):
            return {"type": "PipeWire:Interface:Node", "info": {"props": {
                "media.class": media_class, "api.bluez5.address": mac, "api.bluez5.codec": codec,
            }}}

        other = node("Audio/Sink", "E4:41:22:AE:EE:84", "sbc")
        microphone = node("Audio/Source", address, "msbc")
        unrelated = [other, microphone]

        for reported, expected in (("aac", "AAC"), ("msbc", "MSBC"), (None, ""), ("<img>", "")):
            with self.subTest(reported=reported):
                nodes = unrelated + [node("Audio/Sink", address.lower(), reported)]
                self.assertEqual(bluetooth_codec(nodes, token, product_id), expected)
        self.assertEqual(bluetooth_codec(unrelated, token, product_id), "")
