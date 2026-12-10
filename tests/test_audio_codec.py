import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.audio_codec import bluetooth_codec, device_token, lhdc_profile, probe, select_lhdc


class AudioCodecTests(unittest.TestCase):
    def setUp(self):
        self.product = "067814"
        self.token = device_token("E4:98:E0:4C:54:28", self.product)
        self.card = {
            "name": "bluez_card.E4_98_E0_4C_54_28",
            "active_profile": "a2dp-auto-prefer-quality",
            "profiles": {
                "a2dp-sink-aac": {"description": "A2DP Sink, codec AAC", "available": True},
                "a2dp-sink": {"description": "A2DP Sink, codec LHDC v5", "available": True},
            },
        }

    def test_lhdc_profile_is_selected_by_codec_description_on_matching_card(self):
        other = self.card | {"name": "bluez_card.11_22_33_44_55_66"}
        self.assertEqual(lhdc_profile([other, self.card], self.token, self.product),
                         (self.card["name"], "a2dp-sink"))
        self.assertEqual(lhdc_profile([other], self.token, self.product), ("", ""))
        self.card["profiles"]["a2dp-sink"]["available"] = False
        self.assertEqual(lhdc_profile([self.card], self.token, self.product), (self.card["name"], ""))

    def test_switch_rechecks_profile_and_never_targets_another_card(self):
        with patch("scripts.audio_codec.command_json", return_value=[self.card]), \
                patch("scripts.audio_codec.subprocess.run") as run:
            self.assertEqual(select_lhdc(self.token, self.product), 0)
            self.assertEqual(run.call_args.args[0],
                             ["pactl", "set-card-profile", self.card["name"], "a2dp-sink"])
            run.reset_mock()
            self.assertEqual(select_lhdc("other-token", self.product), 1)
            self.card["profiles"].pop("a2dp-sink")
            self.assertEqual(select_lhdc(self.token, self.product), 1)
            run.assert_not_called()

    def test_probe_distinguishes_missing_codec_from_unavailable_profile(self):
        self.card["profiles"].pop("a2dp-sink")
        with patch("scripts.audio_codec.command_json", side_effect=[[], [self.card]]), \
                patch.object(Path, "is_file", return_value=False):
            self.assertEqual(probe(self.token, self.product), {"codec": "", "lhdc": "missing_codec"})
        with patch("scripts.audio_codec.command_json", side_effect=[[], [self.card]]), \
                patch.object(Path, "is_file", return_value=True):
            self.assertEqual(probe(self.token, self.product), {"codec": "", "lhdc": "no_profile"})

    def test_probe_confirms_lhdc_from_the_sink_without_pactl(self):
        sink = {"type": "PipeWire:Interface:Node", "info": {"props": {
            "media.class": "Audio/Sink", "api.bluez5.address": "E4:98:E0:4C:54:28",
            "api.bluez5.codec": "lhdc_v5",
        }}}
        with patch("scripts.audio_codec.command_json", return_value=[sink]) as command:
            self.assertEqual(probe(self.token, self.product), {"codec": "LHDC v5", "lhdc": "active"})
            command.assert_called_once_with("pw-dump")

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
