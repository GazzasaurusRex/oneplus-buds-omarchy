# OnePlus Buds Control for Omarchy

A native Omarchy bar widget for OnePlus earbuds. See battery levels and the
active Bluetooth codec, switch noise modes from the bar, and manage earbud EQ.

![OnePlus Buds Pro 4 panel on Omarchy](preview.png)

**Status: 0.1.0 release candidate.** Buds Pro and Buds Pro 2 have
maintainer-verified basic controls and native EQ. Buds Pro 4 has hardware-tested
ANC and EQ. Buds 4 and Nord Buds 3 Pro
are Community Tested on contributor hardware. No release tag has been created
yet. This is an independent project, unaffiliated with OnePlus or OPPO.

## What works

- Automatic selection of one connected compatible OnePlus/OPPO device.
- Connection status, battery levels, firmware, and the active codec when PipeWire reports it.
- Optional low-battery desktop alerts for each earbud.
- Read-back-verified ANC On, Off, Transparency and profile-supported strengths.
- Middle-click shortcut for Transparency and the connected model’s noise cancellation mode.
- Model-correct native earbud EQ presets on supported profiles, plus
  custom EQ with JSON export and a per-band restore preview where supported.
- Update notices for standard Git installs, refreshed while the shell is running.
- Icon-only idle widget; hover reveals known batteries, with delayed collapse.
- Responsive panel with full-width device status, balanced ANC/EQ columns when
  space permits, and a compact scrolling fallback on narrow displays.
- A privacy-safe diagnostic report for compatibility investigations.

| Device | Evidence | Tested firmware | ANC strengths |
|---|---|---|---|
| OnePlus Buds Pro | Verified on hardware | 541.541.510 | Light, Deep, Smart |
| OnePlus Buds Pro 2 | Verified on hardware | 196.196.101 | Light, Medium, Deep, Smart |
| OnePlus Buds Pro 4 (`067814`) | Hardware tested for ANC, EQ, In-ear detection, supported tap and slide assignments, and BassWave | 116.116.100 | Off, Transparency, Noise cancellation (High, Moderate, Low, Auto), Adaptive (Less noise, Standard, More noise) |
| OnePlus Buds 4 | Community tested on contributor hardware | 138.138.105 | Light, Medium, Deep, Smart; Adaptive mode |
| OnePlus Nord Buds 3 Pro | Community tested on contributor hardware | 155.155.101 | Low, Moderate, High, Auto |
| Other compatible OnePlus/OPO devices | Experimental if recognised; no verified controls | Unknown | Not exposed |

See [compatibility and limitations](docs/devices/compatibility.md). The Nord
Buds 3 Pro additionally exposes its measured touch assignments, hold cycle,
audited feature switches, BassWave, find-my-earbuds and custom-EQ management;
spatial audio and other HeyMelody features are not implemented controls.

## Compatibility and reports

OnePlus Buds Pro and Buds Pro 2 have maintainer-verified basic controls.
OnePlus Buds Pro 4 has separately verified ANC and EQ operations. Other
recognised OnePlus/OPO-compatible models are
**Experimental** until tested. A model may become **Community Tested** after an
owner reports successful, reproducible checks on their own hardware; that label
does not mean maintainer hardware verification. OnePlus Buds 4 is Community
Tested; ANC, factory EQ and custom EQ writes are enabled only for the operation
classes tested and read back by contributor Joel Tony (@jay-tau). See the
[device record](docs/devices/oneplus-buds-4.md). The Nord Buds 3 Pro is
Community Tested from one owner unit contributed by Jörg Lehmann
([@htwlehmann](https://github.com/htwlehmann)), with operation-specific
permissions. See its
[device record](docs/devices/oneplus-nord-buds-3-pro.md).

Every connected device has a quiet reporting link at the bottom of the control
panel. Verified and Community Tested devices show **Report a problem**;
Experimental devices show **Help add support** with instructions for sharing the
exact model, the diagnostic report, and any controls visible in the phone app.
The panel explains the report contents, proposes
a safe `.txt` filename, lets you choose where to save it, and never uploads it.
After saving, open the [compatibility report template](https://github.com/GazzasaurusRex/oneplus-buds-omarchy/issues/new?template=compatibility.md)
and attach the reviewed report yourself. Reports covering detection, battery, ANC,
Transparency and EQ are welcome even when everything works.

## Requirements

Live-tested with Omarchy **4.5.0-3** for Buds Pro 4, and earlier with
Omarchy **4.0.2-1** and **4.0.3-1**, its
Quickshell/Quattro shell, BlueZ 5.87 and Python 3.14.7. Python 3.11+ is required;
older Python releases have not been tested here.
The native widget needs Omarchy's `qs.Ui` and `qs.Commons` modules, not a standalone
Quickshell session. Other desktop environments can use the CLI only.

Runtime dependencies are system Python, `python-dbus`, BlueZ and the running
Omarchy shell. `bluez-utils` provides Bluetooth setup/diagnostic commands. No PyPI
packages, separate daemon, root access or audio-configuration changes are needed
for normal operation. Check prerequisites from this checkout:

```bash
python3 scripts/check_dependencies.py
systemctl is-active bluetooth
```

If the binding is missing on Omarchy, `omarchy pkg add python-dbus` installs the
Arch package and may request administrator authorization. Use system Python;
isolated virtual environments generally do not see that binding. The preflight
checks availability only and does not connect to the earbuds.

## Install and remove

Install from GitHub using Omarchy's supported installer:

```bash
omarchy plugin add https://github.com/GazzasaurusRex/oneplus-buds-omarchy.git
python3 "$HOME/.config/omarchy/plugins/oneplus-buds.control/scripts/check_dependencies.py"
omarchy plugin enable oneplus-buds.control --section right
```

If the installer offers to enable immediately, decline until the dependency check
passes. This is a release candidate; no tagged release is available yet.

For an existing local checkout, copy it into the user plugin directory without
Git internals or caches. The destination must not already exist:

```bash
python3 scripts/export_plugin.py "$HOME/.config/omarchy/plugins/oneplus-buds.control"
omarchy plugin validate "$HOME/.config/omarchy/plugins/oneplus-buds.control"
omarchy-shell shell rescanPlugins
omarchy plugin enable oneplus-buds.control --section right
```

The exporter writes only to the new destination. Enabling uses Omarchy's supported
layout API; it does not replace your shell configuration. Run these commands inside
your existing Omarchy graphical session. Do not start another Quickshell instance.

See [publication notes](docs/publication.md) for release and marketplace status.
Installation has no dependency hook, so run the dependency check before enabling.

For a Git-managed install at the standard plugin path, the service checks for
updates shortly after startup, every 15 minutes while running, and when you open
the popup if the last check started at least a minute ago. It checks with a
quiet `git fetch origin HEAD`. A notice is shown only
when the checkout is clean, behind that fetched commit, and can fast-forward.
The plugin never merges or installs an update. For GitHub origins, **View
changes** opens a comparison in that origin (including forks); for local and
non-GitHub origins the notice keeps the displayed manual command but omits the
link. The command is `omarchy plugin update oneplus-buds.control`. Copied
exports, symlinked sources, Git worktrees and development checkouts do not fetch
or show the notice.

To stop the helper and hide the widget:

```bash
omarchy plugin disable oneplus-buds.control
```

To remove it:

```bash
omarchy plugin remove oneplus-buds.control
```

Omarchy asks for confirmation; it backs up a copied directory or removes a
Git-managed installation. This does not unpair earbuds or change their last ANC
mode. Removal affects the plugin's layout entry, not unrelated bar settings.

## Use

Pair and connect your earbuds through Omarchy's Bluetooth panel first. This plugin
does not pair devices or connect audio. Keep only one compatible device connected
when using the bar; multi-device selection currently exists only in the CLI.

Hover the earbuds icon to see available battery values. Left-click the widget to
open the panel. Middle-click to toggle between Transparency and Adaptive
(Standard on Buds Pro 4), or Noise cancellation on models without Adaptive.
The shortcut is available when the connected earbuds report both modes as writable.
Noise control and ANC strength appear only when
supported. Selected controls reflect read-back state. A pending request is shown
until verified; an acknowledgement alone never produces a success message.
The header shows the active Bluetooth codec for the connected earbuds when
PipeWire reports one.

**Use LHDC v5** selects the matching Bluetooth playback profile when PipeWire
offers it for your earbuds. If the codec is missing, hover over the disabled
button for setup steps. On Omarchy, one option is the optional AUR package
`pipewire-lhdc-meta`. After installing it, reload and restart the user
WirePlumber service, then disconnect and reconnect the earbuds. The button
uses `pactl` when available, and the codec label confirms the resulting profile.

Use **Low battery alerts** in the popup to turn on desktop notifications at 10%,
15%, or 20%. The setting defaults to Off and is saved across shell restarts.
Each earbud can alert once until it reports a level above the threshold again.
Alerts work with the popup closed and skip charging earbuds and cached readings.
The option is shown when `notify-send` is available.

Wear the earbuds for ANC tests: devices in their case may reject changes. Main
ANC On may choose a device-dependent strength; select a specific strength if you
need one. Cold setup still takes several seconds. ANC changes on a running
controller reuse the authenticated session; recorded timings are in
[the measurement notes](docs/measurements/anc-baseline.md).
Native EQ controls live only in the opened panel. Supported models expose
their hardware-tested factory presets and, where verified, controls generated
from returned custom-band definitions. Changes are written to the earbuds and
persist independently of the Linux audio route—no system-wide software EQ is
installed or configured.

Expand **Custom EQ** and choose **Export** to save the selected profile
as a JSON file. To restore it, select an existing writable custom profile and
use **Import**. Review the gain changes before choosing **Restore
curve**. The backup must match the earbud model and band frequencies. Restoring
changes the selected profile's gains and keeps its name. Backup files include
the source profile name, model, frequencies, and gains.

The tested Pro 2 firmware labels its presets Balanced, Bass, Serenade, Bold, and
Hans Zimmer Soundscape Tuning; the original Buds Pro retains its own four names.

On Buds Pro 4, all five factory presets (Balanced, Bold, Serenade, Bass,
and Dynaudio Featured) were written and read back from Linux and from the
panel. Custom1 (slot 4) was edited and restored in both paths using its
ten-band curve. Creating a flat profile in slot 5 and deleting it passed
in Linux and the panel. Rename in slot 5 passed a separate Linux test.
Linux also recreated Custom1 in slot 4 from an empty catalogue using the
tested layout (31 Hz to 16 kHz, −6 to +6 dB). A fresh session verified the
restored curve and Dynaudio Featured selection. Slot 4 stays protected
from panel rename and delete. See the [Pro 4 test notes](docs/devices/oneplus-buds-pro-4.md).

Pro 4 also supports the verified BassWave toggle and level from −5 to +5,
and In-ear detection that pauses playback on removal. The tap menus offer
tested assignments for both single, double, and triple presses. Both slide
menus offer Volume control and Switch track. Squeeze-and-hold editing remains
read-only. Use the official phone app to restore Gemini assignments.

The Nord Buds 3 Pro exposes Balanced (Default), Serenade and Bass.
The Nord Buds 3 Pro also edits custom curves and manages profiles (create/
rename/delete in its three device slots), and exposes touch, hold-cycle,
feature-switch, BassWave and find controls backed by its own operation
permissions.
Connection startup uses BlueZ availability notifications while retaining bounded
retry fallback; both models' phase-by-phase results are in the
[connection lifecycle measurements](docs/measurements/connection-lifecycle.md).

## CLI and diagnostic reports

The included executable needs no package installation. **Disable the plugin before
running CLI queries or diagnostics**: both use the device's single RFCOMM control
channel. Re-enable afterward to resume monitoring.

```bash
omarchy plugin disable oneplus-buds.control
./oneplus-buds devices
./oneplus-buds status
./oneplus-buds anc status
./oneplus-buds eq status
./oneplus-buds eq list
./oneplus-buds eq set balanced
./oneplus-buds diagnostics --report
omarchy plugin enable oneplus-buds.control --section right
```

Use `./oneplus-buds --help` for all commands. Explicit selection puts
`--device ADDRESS` before the command. `devices` prints Bluetooth addresses for
selection; do not paste it into public issues. The panel report uses the already
connected service and does not alter earbud state. The CLI report is the fallback
when the panel is unavailable. Both omit Bluetooth addresses, device aliases,
user/host identity, home paths, credentials, unrelated devices and raw packets.
Review any report before sharing it. See [CLI details](docs/backend-cli.md).

## Troubleshooting

- **Disconnected icon:** connect earbuds in the Bluetooth panel, check the daemon,
  and ensure only one compatible device is connected. Recovery backs off to 30 s.
- **Missing dbus binding:** run the preflight with system Python and install
  `python-dbus`; pip-only environments are not sufficient.
- **Busy control channel:** disable this plugin before CLI/hardware tools. Also
  close other earbud-control applications; do not restart Bluetooth unnecessarily.
- **ANC change fails:** take both earbuds out of the case, wear them and retry.
  The UI keeps failure visible rather than assuming a change succeeded.
- **Case battery absent:** some responses do not include it; the UI hides missing
  fields. Charging/presence semantics still need deliberate edge-case testing.
- **A physical gesture is not reflected immediately:** notification payload mapping
  is incomplete. Reopening the popup alone does not query fresh hardware state.
  For a fresh check, disable the plugin, query with the CLI, then re-enable it.
- **Widget fails to load:** validate the installed folder and inspect shell logs for
  plugin-specific errors. During development, a unique exported source path may be
  needed because the long-running shell caches QML URLs. See the [integration notes](docs/omarchy-integration.md).

## Development

The backend separates BlueZ discovery, RFCOMM transport, OPO framing, profiles,
features, typed APIs, serialized session ownership and the frontend bridge. QML
owns presentation and one child-process helper; protocol code stays in Python.
See [architecture](docs/backend-api.md), [bridge](docs/frontend-bridge.md),
[protocol](docs/protocols/OPOv1.md) and [contributing](CONTRIBUTING.md).

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
python3 tests/run_qml_hover.py
omarchy plugin validate .
```

Node runs the JavaScript model checks when available. Qt 6 `qmltestrunner` is needed
for the offscreen UI check, which stubs shell services and never contacts hardware.
The Python package metadata is for backend-only distribution; the Omarchy plugin
uses the full repository/export, not a wheel. Building a wheel separately requires
setuptools >=77; that is not a plugin runtime dependency.

## License

MIT; see [LICENSE](LICENSE) and [research provenance](docs/research/open-source.md).
