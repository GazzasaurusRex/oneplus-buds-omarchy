function validPercentage(value) {
  return typeof value === "number" && isFinite(value)
    && value >= 0 && value <= 100
}

function batteryParts(snapshot) {
  var status = snapshot && snapshot.status
  var battery = status && status.battery
  if (!battery || typeof battery !== "object" || Array.isArray(battery)) return []

  var names = [
    { key: "left", short: "L", long: "Left" },
    { key: "right", short: "R", long: "Right" },
    { key: "case", short: "C", long: "Case" }
  ]
  var parts = []
  for (var i = 0; i < names.length; i++) {
    var name = names[i]
    var value = battery[name.key]
    if (!value || !validPercentage(value.percentage)) continue
    parts.push({
      key: name.key,
      short: name.short,
      long: name.long,
      percentage: Math.round(value.percentage),
      charging: value.charging === true,
      lastKnown: value.last_known === true
    })
  }
  return parts
}

function lowBatteryAlerts(snapshot, threshold, notified) {
  if (threshold <= 0 || !snapshot || snapshot.session_connected !== true) return []

  var alerts = []
  for (var part of batteryParts(snapshot)) {
    if (part.key === "case" || part.lastKnown) continue
    if (part.percentage > threshold) {
      delete notified[part.key]
    } else if (!part.charging && !notified[part.key]) {
      notified[part.key] = true
      alerts.push(part.long + " earbud: " + part.percentage + "%")
    }
  }
  return alerts
}

function titleCase(value) {
  var text = String(value || "unavailable").replace(/_/g, " ")
  return text.charAt(0).toUpperCase() + text.slice(1)
}

function ancModes(snapshot) {
  var advertised = snapshot && Array.isArray(snapshot.anc_modes)
    ? snapshot.anc_modes : []
  var labels = {
    off: "Off",
    transparency: "Transparency",
    on: "On",
    adaptive: "Adaptive",
    light: "Light",
    medium: "Medium",
    deep: "Deep",
    smart: "Smart"
  }
  // The device profile may rename the levels the way the phone app does
  // (Low/Moderate/High/Auto on the Nord Buds 3 Pro).
  var profileLabels = snapshot && snapshot.anc_labels ? snapshot.anc_labels : {}
  for (var key in profileLabels) {
    if (Object.prototype.hasOwnProperty.call(profileLabels, key))
      labels[key] = String(profileLabels[key])
  }
  var preferred = ["off", "transparency", "on", "adaptive", "light", "medium", "deep", "smart", "auto"]
  var seen = {}
  var options = []

  function append(mode) {
    var value = String(mode || "")
    if (!value || seen[value]) return
    seen[value] = true
    options.push({ value: value, label: labels[value] || titleCase(value) })
  }

  for (var i = 0; i < preferred.length; i++)
    if (advertised.indexOf(preferred[i]) !== -1) append(preferred[i])
  for (var j = 0; j < advertised.length; j++) append(advertised[j])
  return options
}

function ancGroups(snapshot) {
  var modes = ancModes(snapshot)
  var groups = [
    { title: "Noise control", options: [] },
    { title: "ANC strength", options: [] },
    { title: "Other modes", options: [] },
    { title: "Adaptive", options: [] }
  ]
  var adaptiveLevels = ["adaptive-less-noise", "adaptive", "adaptive-more-noise"]
  if (modes.some(function(option) { return option.value === "adaptive-less-noise" })) {
    groups[1].title = "Noise cancellation"
    adaptiveLevels.forEach(function(value) {
      var option = modes.find(function(item) { return item.value === value })
      if (option) groups[3].options.push(option)
    })
  }
  for (var i = 0; i < modes.length; i++) {
    var option = modes[i]
    if (groups[3].options.length && adaptiveLevels.indexOf(option.value) !== -1) continue
    if (["off", "transparency", "on", "adaptive"].indexOf(option.value) !== -1) {
      groups[0].options.push({value: option.value,
        label: option.value === "on" ? "Noise cancellation" : option.label})
    } else if (["light", "medium", "deep", "smart", "auto"].indexOf(option.value) !== -1) {
      groups[1].options.push(option)
    } else {
      groups[2].options.push(option)
    }
  }
  if (groups[3].options.length) {
    var strengths = ["deep", "medium", "light", "auto"]
    groups[1].options.sort(function(a, b) {
      return strengths.indexOf(a.value) - strengths.indexOf(b.value)
    })
  }
  return groups.filter(function(group) { return group.options.length > 0 })
}

function currentAncMode(snapshot) {
  var status = snapshot && snapshot.status
  if (!status || !status.anc) return ""
  if ((status.anc === "on" || status.anc === "adaptive") && status.anc_level)
    return String(status.anc_level)
  return String(status.anc)
}

function eqPresets(snapshot) {
  var eq = snapshot && snapshot.eq
  return eq && Array.isArray(eq.presets) ? eq.presets : []
}

function customEqEntries(snapshot) {
  var eq = snapshot && snapshot.eq
  return eq && Array.isArray(eq.custom_entries) ? eq.custom_entries : []
}

// Model-specific app labels also act as an allowlist after a profile audit.
// Raw switch replies remain available for diagnostics.
var FEATURE_LABELS = {
  personal_noise: "Personalised noise cancellation",
  bass_engine: "BassWave",
  low_latency: "Low latency game mode",
  wear_detection: "Wear detection",
  click_to_take_photo: "Tap to take photo",
  multipoint: "Dual connection",
  high_quality_audio: "High quality audio",
  spatial_sound: "Spatial audio",
  vocal_enhance: "Vocal enhancement",
  hearing_enhancement: "Hearing enhancement",
  game_equalizer: "Game equalizer",
  collect_logs: "Diagnostic logs",
  zen_mode: "Zen mode",
  game_mode_main: "Game mode"
}

var FEATURE_ORDER = [
  "personal_noise",
  "bass_engine",
  "low_latency",
  "wear_detection",
  "click_to_take_photo",
  "multipoint",
  "high_quality_audio",
  "spatial_sound",
  "vocal_enhance",
  "hearing_enhancement",
  "game_equalizer",
  "zen_mode",
  "game_mode_main",
  "collect_logs"
]

var FEATURE_TOOLTIPS = {
  wear_detection: "Remove either earbud to pause playback; put it back in to resume.",
  click_to_take_photo: "Double-tap either earbud to take a photo in a compatible phone camera app.",
  multipoint: "Connect to two devices at the same time and switch between them. Turning this off may disconnect one device.",
  high_quality_audio: "Enable high-resolution audio with a compatible audio host. Changing this mode may briefly disconnect and reconnect the earbuds."
}

// These values remain in snapshots and diagnostic reports, but setup belongs
// in the phone app or their Linux-host effect still needs independent evidence.
// BassWave has one dedicated, model-aware section instead of a duplicate row.
var PRO2_HIDDEN_PANEL_FEATURES = {
  personal_noise: true,
  click_to_take_photo: true,
  hearing_enhancement: true,
  low_latency: true,
  high_quality_audio: true,
  bass_engine: true
}

function featureList(snapshot) {
  var switches = snapshot && snapshot.feature_switches
  if (!switches || typeof switches !== "object") return []
  var writable = snapshot && Array.isArray(snapshot.writable_features)
    ? snapshot.writable_features : []
  var labels = snapshot && snapshot.feature_labels
  var result = []
  for (var i = 0; i < FEATURE_ORDER.length; i++) {
    var name = FEATURE_ORDER[i]
    if (snapshot.status?.product_id === "062014" && PRO2_HIDDEN_PANEL_FEATURES[name]) continue
    if (labels && typeof labels[name] !== "string") continue
    if (typeof switches[name] === "boolean")
      result.push({ name: name, label: (labels && labels[name]) || FEATURE_LABELS[name] || titleCase(name),
        tooltip: name === "wear_detection" && snapshot.status
          && snapshot.status.product_id === "067814"
          ? "Remove an earbud to pause playback." : (FEATURE_TOOLTIPS[name] || ""),
        enabled: switches[name],
        writable: writable.indexOf(name) !== -1 })
  }
  return result
}

function compatibility(snapshot) {
  var value = snapshot ? String(snapshot.compatibility || "") : ""
  // Pro 4 has operation-specific write permissions but is hardware tested.
  if (value === "experimental" && snapshot.status?.product_id === "067814") return "verified"
  if (value === "verified" || value === "community_tested") return value
  return value ? "experimental" : ""
}

function compatibilityLabel(snapshot) {
  var value = compatibility(snapshot)
  if (value === "verified") return "Verified"
  if (value === "community_tested") return "Community tested"
  if (value === "experimental") return "Experimental device"
  return ""
}

function reportActionLabel(snapshot) {
  return compatibility(snapshot) === "experimental"
    ? "Help add support" : "Report a problem"
}

var COMPATIBILITY_ISSUE_URL = "https://github.com/GazzasaurusRex/oneplus-buds-omarchy/issues/new?template=compatibility.md"

function safeReportModel(snapshot) {
  var status = snapshot && snapshot.status
  var model = status && status.model ? String(status.model).trim() : ""
  if (!model || model.length > 60) return ""
  if (!/^oneplus\b.*\bbuds\b/i.test(model)
      && !/^oppo\b.*\b(?:buds|enco)\b/i.test(model)) return ""
  if (!/^[A-Za-z0-9][A-Za-z0-9 .()+_-]*$/.test(model)) return ""
  if (/(?:[0-9a-f]{2}:){5}[0-9a-f]{2}/i.test(model)
      || /\b[0-9a-f]{6,}\b/i.test(model)) return ""
  return model
}

function reportFilename(snapshot, date) {
  var when = date instanceof Date && !isNaN(date.getTime()) ? date : new Date()
  var year = String(when.getFullYear()).padStart(4, "0")
  var month = String(when.getMonth() + 1).padStart(2, "0")
  var day = String(when.getDate()).padStart(2, "0")
  var model = safeReportModel(snapshot)
  var slug = model.toLowerCase().replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
  if (!slug) slug = "oneplus-buds"
  return slug + "-report-" + year + "-" + month + "-" + day + ".txt"
}

function textReportUrl(value) {
  var url = String(value || "")
  if (/\.txt$/i.test(url)) return url
  var slash = url.lastIndexOf("/")
  var dot = url.lastIndexOf(".")
  if (dot > slash) url = url.slice(0, dot)
  return url + ".txt"
}

function reportLocationLabel(fileUrl, filename, homeUrl) {
  var url = String(fileUrl || "")
  if (url.indexOf("file://") !== 0) return String(filename || "")
  try {
    var path = decodeURIComponent(url.slice(7))
    var home = String(homeUrl || "")
    if (home.indexOf("file://") === 0) home = decodeURIComponent(home.slice(7))
    if (home && (path === home || path.indexOf(home + "/") === 0))
      path = "~" + path.slice(home.length)
    return path || String(filename || "")
  } catch (_error) {
    return String(filename || "")
  }
}

function compatibilityIssueUrl(snapshot) {
  var model = safeReportModel(snapshot)
  if (!model) return COMPATIBILITY_ISSUE_URL
  return COMPATIBILITY_ISSUE_URL + "&title="
    + encodeURIComponent("[Compatibility] " + model)
}

function presentation(connection, snapshot) {
  var connected = connection === "connected"
  var parts = connected ? batteryParts(snapshot) : []
  var labels = []
  var details = []
  for (var i = 0; i < parts.length; i++) {
    var suffix = parts[i].charging ? "⚡" : ""
    if (parts[i].lastKnown) suffix = "*"
    labels.push(parts[i].short + " " + parts[i].percentage + "%" + suffix)
    details.push(parts[i].long + ": " + parts[i].percentage + "%"
      + (parts[i].lastKnown ? " (last known)"
         : parts[i].charging ? " (charging)" : ""))
  }

  var status = snapshot && snapshot.status
  var model = status && status.model ? String(status.model) : "OnePlus earbuds"
  var tooltip = model + "\n" + titleCase(connection)
  if (details.length) tooltip += "\n" + details.join(" · ")

  return {
    connected: connected,
    icon: connected ? "󰋋" : "󰟎",
    label: labels.join("  "),
    tooltip: tooltip
  }
}

if (typeof module !== "undefined") {
  module.exports = {
    batteryParts: batteryParts,
    lowBatteryAlerts: lowBatteryAlerts,
    ancModes: ancModes,
    ancGroups: ancGroups,
    currentAncMode: currentAncMode,
    eqPresets: eqPresets,
    customEqEntries: customEqEntries,
    featureList: featureList,
    compatibility: compatibility,
    compatibilityLabel: compatibilityLabel,
    reportActionLabel: reportActionLabel,
    safeReportModel: safeReportModel,
    reportFilename: reportFilename,
    textReportUrl: textReportUrl,
    reportLocationLabel: reportLocationLabel,
    compatibilityIssueUrl: compatibilityIssueUrl,
    COMPATIBILITY_ISSUE_URL: COMPATIBILITY_ISSUE_URL,
    presentation: presentation,
    validPercentage: validPercentage
  }
}
