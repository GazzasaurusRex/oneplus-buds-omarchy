# Changelog

## Unreleased — 0.1.0 release candidate

- Show the connected earbuds' PipeWire audio codec in the popup when available.
- Add a **Use LHDC v5** button for available playback profiles and setup
  instructions in the tooltip when the optional codec is missing.

- Add a Community Tested OnePlus Nord Buds 3 Pro profile (064414) from one
  owner unit on recorded firmware 155.155.101: ANC Off/On/Transparency and the
  Low/Moderate/High/Auto strengths with the English app display labels, and
  the three measured factory EQ presets Balanced (Default), Serenade and Bass.
- Confirm Auto through the device's latest selected-mode notification when the state
  query reports the concrete adaptive intensity. Active-intensity pushes and
  foreign-sequence responses never replace the selection, and an
  acknowledgement alone is never success. Selected-mode pushes also let the
  panel follow phone-app noise-control changes on every profile.
- Reuse the authenticated controller session for all ANC modes, not only the
  parent modes; measured Nord strength transitions dropped from ~15.5 s to
  ~0.3 s frontend-confirmed. One-shot calls keep the legacy path.
- Extend the Nord profile with its remaining measured features, each gated by
  its own operation permission: custom-EQ curve editing and profile management
  (create/rename/delete, Nord-only), touch assignments and the shared hold
  cycle, six audited feature switches, BassWave level, find-my-earbuds and
  case-battery caching. Other models keep their current permissions; untested
  writes stay disabled.
- Add the panel controls for those features (custom-EQ curve editor, touch and
  hold-cycle editors, feature switches with model labels, BassWave slider,
  find play/stop, cached case battery). Device rename and the raw diagnostic
  query are deliberately excluded.
- Tolerate malformed protocol frames and unexpected helper errors, and restart
  an exited helper with backoff instead of staying dead until a shell reload.
- Sync phone-app feature switch and bass state on the warm session and read
  case battery through a non-blocking background query.
- Add a Community Tested OnePlus Buds 4 profile: ANC mode and strengths
  matching HeyMelody's commands, the new Adaptive parent mode, and Buds 4
  factory EQ IDs (Serenade and Bass are swapped relative to the Pro 2).
  Feature switches whose shared names are unconfirmed on a model stay unnamed.
- Allow only explicitly authorized Community Tested write classes, independently
  gating ANC, factory EQ and custom EQ. All three are enabled for Buds 4 from
  contributor hardware tests and fresh read-back evidence, without classifying
  the device as maintainer Verified.
- Distinguish Verified, Community Tested and Experimental device evidence in the
  backend and panel; only Buds Pro and Buds Pro 2 remain hardware-verified.
- Add a compact experimental-device notice and user-controlled compatibility
  report workflow, available to every connected device, with backend privacy
  redaction and no automatic upload.
- Propose privacy-safe model/date report filenames and guide successful saves to
  the dedicated GitHub compatibility template for manual attachment.
- Simplify public issue templates around the generated report and plain-language
  physical compatibility checks.
- Clarify marketplace metadata, compatibility documentation and GitHub issue
  intake for untested OnePlus/OPO-compatible models.

- Hardware-verified OnePlus Buds Pro and Buds Pro 2 identity, battery, firmware,
  ANC On/Off/Transparency and supported strengths.
- Generic transport-independent OPO framing, RFCOMM transport, device profiles,
  typed backend, privacy-safe diagnostics and serialized session ownership.
- Persistent authenticated sessions for verified main-mode changes; recorded
  warm transition medians of 260 ms on Pro and 167 ms on Pro 2. Audible response
  time was not measured; explicit strengths retain conservative setup.
- Combined Omarchy service/bar plugin with one backend helper and reconnect logic.
- Compact idle icon, battery hover expansion and delayed collapse.
- Responsive themed panel with full-width device status, balanced noise-control
  and earbud-EQ columns, compact preset/custom-EQ grids, and a narrow scrolling
  fallback.
- Native earbud EQ with model-specific verified presets, fresh read-back, Pro 2
  device-defined six-band custom curves, and capability-driven panel controls.
- Live EQ-panel acceptance on both reference models, including device switching,
  HeyMelody-originated state reload, and closed-case power-cycle persistence.
- Fixed Pro 2 custom-slot selection being reset by routine snapshot replacement;
  current HeyMelody names and protocol ID 7 are hardware-mapped on firmware
  `196.196.101`.
- Restored helper startup on Omarchy 4.0.3 by resolving the bundled executable
  relative to the service component instead of private manifest metadata.
- Added a privacy-reviewed live panel screenshot for the marketplace preview.
- Publication documentation, MIT license, dependency preflight, checkout-local
  CLI launcher and clean plugin exporter.

No public release or marketplace listing has been made.
