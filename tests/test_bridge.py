import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from unittest.mock import patch

from oneplus_buds.bluez import Device
from oneplus_buds.bridge import BudsFrontendBridge, serialize_snapshot
from oneplus_buds.models import (ControllerSnapshot, ControlResult, EqControlResult,
                                 EqStatusResult, StatusResult)
from oneplus_buds.protocol import EqBand, EqEntry
from oneplus_buds.profiles import PROFILES
from oneplus_buds.service import ServiceState


DEVICE = Device(
    address="AA:BB:CC:DD:EE:FF",
    name="OnePlus Buds Pro 2",
    connected=True,
    uuids=("0000079a-d102-11e1-9b23-00025b00a5a5",),
    battery=80,
)
STATUS = StatusResult(
    device=DEVICE,
    product_id="062014",
    model="OnePlus Buds Pro 2",
    remote_version=(),
    firmware_version="196.196.101",
    battery={"left": {"percentage": 80, "charging": False}},
    anc="off",
    anc_level=None,
)
SNAPSHOT = ControllerSnapshot(
    status=STATUS,
    feature_switches={"multipoint": True},
    session_connected=True,
    advertised_event_codes=(1, 2),
    notification_event_codes=(4,),
    ignored_frames=3,
    reconnect_count=1,
    generation=2,
)
EQ_STATUS = EqStatusResult(
    DEVICE.name, "062014", DEVICE.name, 4, "Custom", "custom",
    ({"id": 0, "key": "balanced", "name": "Balanced"},),
    (EqEntry(4, "Custom", True, -6, 6, (EqBand(62, 3),)),), 1,
)
EQ_SNAPSHOT = ControllerSnapshot(
    status=STATUS, feature_switches={}, session_connected=True,
    advertised_event_codes=(), notification_event_codes=(), ignored_frames=0,
    reconnect_count=0, generation=3, eq_status=EQ_STATUS,
)


class BridgeTests(unittest.TestCase):
    def test_snapshot_serialization_is_json_compatible_and_address_free(self):
        payload = serialize_snapshot(SNAPSHOT)
        encoded = json.dumps(payload)
        self.assertNotIn(DEVICE.address, encoded)
        self.assertEqual(payload["status"]["model"], "OnePlus Buds Pro 2")
        self.assertEqual(payload["advertised_event_codes"], [1, 2])
        self.assertEqual(payload["feature_switches"], {"multipoint": True})
        self.assertEqual(payload["compatibility"], "verified")
        self.assertIn("anc", payload["capabilities"])
        self.assertIn("multipoint", payload["capabilities"])
        self.assertIn("transparency", payload["anc_modes"])
        self.assertEqual((payload["bass_level_min"], payload["bass_level_max"]), (-5, 5))
        self.assertTrue(payload["bass_level_writable"])
        self.assertFalse(payload["bass_toggle_writable"])

    def test_panel_hidden_switches_remain_available_to_diagnostics(self):
        switches = {
            "personal_noise": True,
            "click_to_take_photo": False,
            "hearing_enhancement": True,
            "low_latency": False,
            "high_quality_audio": False,
        }
        payload = serialize_snapshot(replace(SNAPSHOT, feature_switches=switches))
        self.assertEqual(payload["feature_switches"], switches)
        self.assertTrue(set(switches).issubset(payload["capabilities"]))

    def test_only_two_reference_models_are_hardware_verified(self):
        self.assertEqual(PROFILES["060C14"].compatibility, "verified")
        self.assertEqual(PROFILES["062014"].compatibility, "verified")
        self.assertFalse(any(
            profile.compatibility == "verified"
            for product_id, profile in PROFILES.items()
            if product_id not in {"060C14", "062014"}
        ))

    def test_unknown_recognised_product_is_experimental(self):
        unknown = replace(STATUS, product_id="A1B2C3", model=None)
        payload = serialize_snapshot(replace(SNAPSHOT, status=unknown))
        self.assertEqual(payload["compatibility"], "experimental")
        self.assertEqual(payload["capabilities"], ["multipoint"])
        self.assertEqual(payload["anc_modes"], [])

    def test_community_tested_profile_has_distinct_state_without_verified_writes(self):
        community = replace(
            PROFILES["062014"], product_id="C0FFEE", name="Community model",
            compatibility="community_tested",
        )
        status = replace(STATUS, product_id="C0FFEE", model="Community model")
        with patch.dict(PROFILES, {"C0FFEE": community}):
            payload = serialize_snapshot(replace(SNAPSHOT, status=status))
        self.assertEqual(payload["compatibility"], "community_tested")
        self.assertFalse(community.verified)
        self.assertEqual(payload["anc_modes"], [])
        self.assertFalse(payload["eq_write_verified"])
        self.assertFalse(payload["custom_eq_write_verified"])

    def test_community_tested_writes_require_operation_level_hardware_evidence(self):
        buds_4 = PROFILES["065414"]
        self.assertEqual(buds_4.compatibility, "community_tested")
        self.assertFalse(buds_4.verified)
        self.assertEqual(
            buds_4.community_write_permissions,
            frozenset({"anc", "eq_preset", "custom_eq"}),
        )
        self.assertTrue(buds_4.can_write("anc"))
        self.assertTrue(buds_4.can_write("eq_preset"))
        self.assertTrue(buds_4.can_write("custom_eq"))
        status = replace(STATUS, product_id="065414", model="OnePlus Buds 4")
        payload = serialize_snapshot(replace(SNAPSHOT, status=status))
        self.assertEqual(payload["compatibility"], "community_tested")
        self.assertIn("adaptive", payload["anc_modes"])
        self.assertTrue(payload["eq_write_verified"])
        self.assertTrue(payload["custom_eq_write_verified"])
        experimental = replace(buds_4, compatibility="experimental")
        self.assertFalse(experimental.verified)
        self.assertFalse(experimental.can_write("anc"))

    def test_nord_snapshot_exposes_auto_labels_and_only_tested_write_classes(self):
        nord = PROFILES["064414"]
        self.assertEqual(nord.compatibility, "community_tested")
        self.assertFalse(nord.verified)
        self.assertEqual(nord.community_write_permissions,
                         frozenset({"anc", "eq_preset", "custom_eq", "touch",
                                    "hold_cycle", "feature_switch", "bass_level", "find"}))
        status = replace(STATUS, product_id="064414", model="OnePlus Nord Buds 3 Pro")
        payload = serialize_snapshot(replace(SNAPSHOT, status=status))
        self.assertEqual(payload["compatibility"], "community_tested")
        self.assertIn("auto", payload["anc_modes"])
        self.assertEqual(payload["anc_labels"],
                         {"deep": "High", "medium": "Moderate", "light": "Low", "auto": "Auto"})
        self.assertTrue(payload["eq_write_verified"])
        self.assertTrue(payload["custom_eq_write_verified"])

    def test_existing_profiles_keep_default_labels(self):
        payload = serialize_snapshot(SNAPSHOT)
        self.assertEqual(payload["anc_labels"], {})

    def test_feature_snapshot_fields_reflect_operation_permissions(self):
        from oneplus_buds.touch import TouchBinding
        nord_status = replace(STATUS, product_id="064414", model="OnePlus Nord Buds 3 Pro")
        nord = serialize_snapshot(replace(
            SNAPSHOT, status=nord_status, session_connected=True,
            touch_bindings=(TouchBinding(1, 1, 2, 6),), hold_cycle_mask=6))
        self.assertTrue(nord["touch_controls"][0]["writable"])
        self.assertTrue(nord["hold_cycle"]["writable"])
        self.assertEqual((nord["bass_level_min"], nord["bass_level_max"]), (-10, 10))
        self.assertTrue(nord["bass_level_writable"])
        self.assertTrue(nord["bass_toggle_writable"])
        self.assertEqual(nord["custom_eq_max"], 3)
        self.assertIn("wear_detection", nord["writable_features"])
        self.assertEqual(nord["feature_labels"]["bass_engine"], "BassWave")
        buds4_status = replace(STATUS, product_id="065414", model="OnePlus Buds 4")
        buds4 = serialize_snapshot(replace(
            SNAPSHOT, status=buds4_status, session_connected=True,
            touch_bindings=(TouchBinding(1, 1, 2, 6),)))
        self.assertFalse(buds4["touch_controls"][0]["writable"])
        self.assertIsNone(buds4["hold_cycle"])
        self.assertIsNone(buds4["feature_labels"])


    def test_community_write_permissions_do_not_authorize_other_classes(self):
        anc_only = replace(
            PROFILES["065414"],
            product_id="C0FFEE",
            community_write_permissions=frozenset({"anc"}),
        )
        status = replace(STATUS, product_id="C0FFEE", model="Community ANC model")
        with patch.dict(PROFILES, {"C0FFEE": anc_only}):
            payload = serialize_snapshot(replace(SNAPSHOT, status=status))
        self.assertTrue(anc_only.can_write("anc"))
        self.assertFalse(anc_only.can_write("eq_preset"))
        self.assertFalse(anc_only.can_write("custom_eq"))
        self.assertNotEqual(payload["anc_modes"], [])
        self.assertFalse(payload["eq_write_verified"])
        self.assertFalse(payload["custom_eq_write_verified"])

    def test_verified_profiles_retain_all_write_classes(self):
        for product_id in ("060C14", "062014"):
            profile = PROFILES[product_id]
            self.assertTrue(profile.verified)
            self.assertTrue(profile.can_write("anc"))
            self.assertTrue(profile.can_write("eq_preset"))
            self.assertTrue(profile.can_write("custom_eq"))

    def test_callbacks_are_marshaled_through_dispatcher(self):
        emitted = []
        queued = []
        bridge = BudsFrontendBridge(
            emitted.append,
            controller=FakeController(),
            dispatch=queued.append,
        )
        bridge._on_state(ServiceState("disconnected", 2, 4.0, "gone"))
        bridge._on_snapshot(SNAPSHOT)
        self.assertEqual(emitted, [])
        self.assertEqual(len(queued), 2)
        for callback in queued:
            callback()
        self.assertEqual(emitted[0]["type"], "connection")
        self.assertEqual(emitted[0]["retry_delay"], 4.0)
        self.assertEqual(emitted[1]["snapshot"]["generation"], 2)

    def test_run_delegates_to_service_runner(self):
        bridge = BudsFrontendBridge(lambda _event: None, controller=FakeController())
        runner = FakeRunner()
        bridge.runner = runner
        cancelled = object()
        self.assertIs(bridge.run(cancelled), SNAPSHOT)
        self.assertIs(runner.cancelled, cancelled)

    def test_snapshot_and_refresh_commands_use_controller(self):
        emitted = []
        controller = FakeController()
        bridge = BudsFrontendBridge(emitted.append, controller=controller)
        current = bridge.execute("snapshot", request_id=7)
        refreshed = bridge.execute("refresh")
        self.assertTrue(current["ok"])
        self.assertEqual(current["request_id"], 7)
        self.assertTrue(refreshed["ok"])
        self.assertEqual(controller.refreshes, 1)
        self.assertEqual(emitted[-1]["type"], "snapshot")

    def test_set_anc_returns_verified_result_and_emits_snapshot(self):
        emitted = []
        controller = FakeController()
        response = BudsFrontendBridge(emitted.append, controller=controller).execute(
            "set_anc", {"mode": "transparency"}, request_id="anc-1"
        )
        self.assertTrue(response["ok"])
        self.assertEqual(response["result"]["anc"], "transparency")
        self.assertTrue(response["result"]["verified"])
        self.assertEqual(controller.anc_modes, ["transparency"])
        self.assertEqual(emitted[-1]["type"], "snapshot")

    def test_eq_commands_are_typed_verified_and_emit_fresh_state(self):
        emitted = []
        controller = FakeController()
        bridge = BudsFrontendBridge(emitted.append, controller=controller)
        status = bridge.execute("eq_status")
        preset = bridge.execute("set_eq", {"preset": "balanced"})
        custom = bridge.execute("set_custom_eq", {"entry_id": 4, "gains_db": [3]})
        self.assertEqual(status["result"]["current_name"], "Custom")
        self.assertTrue(preset["result"]["verified"])
        self.assertTrue(custom["result"]["verified"])
        self.assertEqual(controller.eq_targets, ["balanced"])
        self.assertEqual(controller.custom_targets, [(4, (3,))])
        self.assertEqual(emitted[-1]["snapshot"]["eq"]["current_id"], 4)

    def test_malformed_custom_eq_never_reaches_controller(self):
        controller = FakeController()
        response = BudsFrontendBridge(lambda _event: None, controller=controller).execute(
            "set_custom_eq", {"entry_id": 4, "gains_db": [True]}
        )
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "invalid_parameters")
        self.assertEqual(controller.custom_targets, [])

    def test_custom_eq_backup_preview_checks_target_and_never_writes_the_curve(self):
        controller = FakeController()
        device_id = "a" * 64
        controller.current_snapshot = replace(EQ_SNAPSHOT, find_device_id=device_id)
        bridge = BudsFrontendBridge(lambda _event: None, controller=controller)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "custom.json"
            params = {"entry_id": 4, "device_id": device_id, "path": str(path)}
            self.assertTrue(bridge.execute("export_custom_eq", params)["ok"])
            original = path.read_text(encoding="utf-8")
            self.assertNotIn(DEVICE.address, original)
            self.assertFalse(bridge.execute("export_custom_eq", params)["ok"])
            self.assertEqual(path.read_text(encoding="utf-8"), original)
            result = bridge.execute("preview_custom_eq", params)
            self.assertEqual(result["result"], {
                "profile_name": "Custom", "frequencies_hz": [62], "gains_db": [3],
            })
            for changes in ({"product_id": "067814"}, {"frequencies_hz": [125]},
                            {"gains_db": [7]}, {"gains_db": [True]}, {"version": True}):
                path.write_text(json.dumps(json.loads(original) | changes), encoding="utf-8")
                self.assertFalse(bridge.execute("preview_custom_eq", params)["ok"])
            path.write_text(original, encoding="utf-8")
            invalid_target = params | {"device_id": "b" * 64}
            self.assertFalse(bridge.execute("preview_custom_eq", invalid_target)["ok"])
        self.assertEqual(controller.custom_targets, [])

    def test_verified_response_does_not_reacquire_snapshot_during_recovery(self):
        controller = FakeController()
        with patch.object(controller, 'snapshot', side_effect=AssertionError('second lock acquisition')):
            response = BudsFrontendBridge(lambda _: None, controller=controller).execute(
                'set_anc', {'mode': 'off'})
        self.assertTrue(response['ok'])

    def test_invalid_commands_and_parameters_are_structured_errors(self):
        bridge = BudsFrontendBridge(lambda _event: None, controller=FakeController())
        unknown = bridge.execute("delete_everything")
        invalid = bridge.execute("set_anc", {})
        extra = bridge.execute("snapshot", {"raw": True})
        wrong_type = bridge.execute("refresh", ["unexpected"])
        self.assertEqual(unknown["error"]["code"], "unknown_command")
        self.assertEqual(invalid["error"]["code"], "invalid_parameters")
        self.assertEqual(extra["error"]["code"], "invalid_parameters")
        self.assertEqual(wrong_type["error"]["code"], "invalid_parameters")

    def test_command_errors_redact_device_address(self):
        controller = FakeController(error=RuntimeError(f"device {DEVICE.address} disappeared"))
        response = BudsFrontendBridge(lambda _event: None, controller=controller).execute("refresh")
        encoded = json.dumps(response)
        self.assertFalse(response["ok"])
        self.assertNotIn(DEVICE.address, encoded)
        self.assertIn("[device]", response["error"]["message"])

    def test_report_command_is_read_only_and_saves_backend_built_report(self):
        controller = FakeController()
        bridge = BudsFrontendBridge(lambda _event: None, controller=controller)
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "compatibility.json"
            response = bridge.execute(
                "save_diagnostic_report", {"path": destination.as_uri()}, request_id=8
            )
            report = json.loads(destination.read_text())
        self.assertTrue(response["ok"])
        self.assertEqual(response["result"]["filename"], "compatibility.json")
        self.assertEqual(report["device"]["product_id"], "062014")
        self.assertEqual(controller.refreshes, 0)
        self.assertEqual(controller.anc_modes, [])
        self.assertEqual(controller.eq_targets, [])
        self.assertEqual(controller.custom_targets, [])


class FakeController:
    def __init__(self, error=None):
        self.address = DEVICE.address
        self.error = error
        self.refreshes = 0
        self.anc_modes = []
        self.eq_targets = []
        self.custom_targets = []
        self.current_snapshot = SNAPSHOT

    def snapshot(self):
        return self.current_snapshot

    def refresh(self):
        self.refreshes += 1
        if self.error:
            raise self.error
        return SNAPSHOT

    def set_anc(self, mode):
        self.anc_modes.append(mode)
        return ControlResult(
            name=DEVICE.name,
            product_id="062014",
            anc=mode,
            anc_level=None,
            set_status=0,
            verified=True,
        )

    def set_anc_with_snapshot(self, mode):
        return self.set_anc(mode), SNAPSHOT

    def eq_status(self):
        self.current_snapshot = EQ_SNAPSHOT
        return EQ_STATUS

    def set_eq(self, preset):
        self.eq_targets.append(preset)
        return EqControlResult(DEVICE.name, "062014", 0, "Balanced", 4, "Custom", 0, True)

    def set_custom_eq(self, entry_id, gains):
        self.custom_targets.append((entry_id, gains))
        return EqControlResult(DEVICE.name, "062014", entry_id, "Custom", 0, "Balanced", 0, True)


class FakeRunner:
    def run(self, cancelled):
        self.cancelled = cancelled
        return SNAPSHOT


if __name__ == "__main__":
    unittest.main()
