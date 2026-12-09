import QtQuick
import QtCore
import Quickshell
import Quickshell.Io
import "BarModel.js" as BarModel
import "BridgeModel.js" as BridgeModel

Item {
  id: root

  property var shell: null
  property var manifest: null
  property var state: BridgeModel.initialState()
  property int nextRequestId: 1
  property bool stopping: false
  property var lifecycleObservations: []
  property var lowBatteryNotified: Object.create(null)
  readonly property string notificationExecutable: localPath(StandardPaths.findExecutable("notify-send"))
  readonly property bool batteryAlertsSupported: notificationExecutable !== ""
  readonly property int batteryAlertThreshold: batterySettings.threshold
  // The helper is a child process that can die (driver error, vanished D-Bus
  // object, killed process). Restart it with a backoff instead of staying dead.
  property int restartAttempt: 0
  property int restartDelayMs: 1000
  property double lastPluginUpdateCheckMs: 0
  property var pluginUpdate: ({
    eligible: false, available: false, view_url: "",
    manual_command: "omarchy plugin update oneplus-buds.control", commits_behind: 0
  })

  function observeLifecycle(phase, productId) {
    lifecycleObservations = lifecycleObservations.concat([{
      phase: phase, unix_ms: Date.now(), product_id: productId || null
    }]).slice(-32)
  }

  function scheduleHelperRestart() {
    if (stopping) return
    restartAttempt += 1
    restartDelayMs = Math.min(restartDelayMs * 2, 30000)
    restartTimer.interval = restartDelayMs
    restartTimer.restart()
  }

  readonly property string helperPath: localPath(Qt.resolvedUrl("oneplus-buds-bridge"))
  readonly property string pluginRoot: localPath(Qt.resolvedUrl(".")).replace(/\/$/, "")
  readonly property string updateHelperPath: localPath(
    Qt.resolvedUrl("scripts/check_plugin_update.py"))
  readonly property string connection: String(state.connection || "stopped")
  readonly property var snapshot: state.snapshot || null
  readonly property var lastResponse: state.lastResponse || null
  readonly property string lastError: String(state.lastError || "")

  Settings {
    id: batterySettings
    location: String(StandardPaths.writableLocation(StandardPaths.ConfigLocation))
      + "/omarchy/oneplus-buds-control.ini"
    category: "BatteryAlerts"
    property int threshold: 0
  }

  function setBatteryAlertThreshold(threshold) {
    if ([0, 10, 15, 20].indexOf(threshold) === -1 || threshold === batterySettings.threshold) return
    lowBatteryNotified = Object.create(null)
    batterySettings.threshold = threshold
  }

  function checkLowBattery() {
    if (!batteryAlertsSupported || batteryAlertThreshold === 0 || connection !== "connected"
        || snapshot?.session_connected !== true || !snapshot.find_device_id) return
    var device = snapshot.find_device_id
    var notified = lowBatteryNotified[device] || {}
    lowBatteryNotified[device] = notified
    var alerts = BarModel.lowBatteryAlerts(snapshot, batteryAlertThreshold, notified)
    if (alerts.length) {
      Quickshell.execDetached([notificationExecutable, "--app-name=OnePlus Buds Control",
        "--icon=battery-low", "Earbud battery low", alerts.join("\n")])
    }
  }

  function localPath(url) {
    var value = String(url || "")
    return value.indexOf("file://") === 0
      ? decodeURIComponent(value.slice(7)) : value
  }

  function startHelper() {
    if (!stopping && helperPath && !helper.running) {
      helper.command = [helperPath]
      helper.running = true
    }
  }

  function startPluginUpdateCheck() {
    if (stopping || updateCheck.running || !updateHelperPath || !pluginRoot) return
    var now = Date.now()
    var elapsed = now - lastPluginUpdateCheckMs
    if (elapsed >= 0 && elapsed < 60000) return
    lastPluginUpdateCheckMs = now
    updateCheckInterval.restart()
    updateCheck.command = [updateHelperPath, pluginRoot]
    updateCheck.running = true
  }

  function handlePluginUpdate(line) {
    try {
      var value = JSON.parse(String(line || ""))
      var url = String(value.view_url || "")
      var command = String(value.manual_command || "")
      var safe = value.available === true
        && command === "omarchy plugin update oneplus-buds.control"
      var safeUrl = url.indexOf("https://github.com/") === 0
        && url.length <= 500
      pluginUpdate = {
        eligible: value.eligible === true,
        available: safe,
        view_url: safe && safeUrl ? url : "",
        manual_command: "omarchy plugin update oneplus-buds.control",
        commits_behind: safe ? Math.max(1, Math.min(9999, Number(value.commits_behind) || 1)) : 0
      }
    } catch (_error) {
      pluginUpdate = {
        eligible: false, available: false, view_url: "",
        manual_command: "omarchy plugin update oneplus-buds.control", commits_behind: 0
      }
    }
  }

  function handleLine(line) {
    var parsed = BridgeModel.parseLine(line)
    if (!parsed.ok) {
      state = {
        connection: state.connection,
        snapshot: state.snapshot,
        lastResponse: state.lastResponse,
        lastError: parsed.error
      }
      return
    }
    var previous = state
    state = BridgeModel.applyMessage(state, parsed.message)
    if (parsed.message.type === "snapshot") checkLowBattery()
    if (state.connection !== previous.connection)
      observeLifecycle("frontend_" + state.connection, null)
    // A working connection resets the restart backoff.
    if (state.connection === "connected" && previous.connection !== "connected") {
      restartAttempt = 0
      restartDelayMs = 1000
    }
    var status = state.snapshot && state.snapshot.status
    var oldStatus = previous.snapshot && previous.snapshot.status
    if (status && state.snapshot.session_connected
        && (!oldStatus || !previous.snapshot.session_connected
            || oldStatus.product_id !== status.product_id))
      observeLifecycle("frontend_first_usable", status.product_id)
  }

  function request(command, parameters) {
    if (!helper.running) return null
    var requestId = nextRequestId++
    helper.write(JSON.stringify({
      request_id: requestId,
      command: command,
      parameters: parameters === undefined ? {} : parameters
    }) + "\n")
    return requestId
  }

  function refresh() {
    return request("refresh", {})
  }

  function setAnc(mode) {
    return request("set_anc", { mode: String(mode || "") })
  }

  function eqStatus() {
    return request("eq_status", {})
  }

  function setEq(preset) {
    return request("set_eq", { preset: String(preset || "") })
  }

  function setCustomEq(entryId, gains, deviceId, frequencies) {
    var params = { entry_id: Number(entryId), gains_db: gains }
    if (deviceId) params.device_id = String(deviceId)
    if (frequencies) params.frequencies_hz = frequencies
    return request("set_custom_eq", params)
  }

  function customEqBackup(command, path, entryId, deviceId) {
    return request(command, {path: localPath(path), entry_id: entryId, device_id: deviceId})
  }

  function createCustomEq(name, deviceId) {
    var params = { name: String(name || "") }
    if (deviceId) params.device_id = String(deviceId)
    return request("create_custom_eq", params)
  }

  function renameCustomEq(entryId, name, deviceId) {
    var params = { entry_id: Number(entryId), name: String(name || "") }
    if (deviceId) params.device_id = String(deviceId)
    return request("rename_custom_eq", params)
  }

  function deleteCustomEq(entryId, deviceId) {
    var params = { entry_id: Number(entryId) }
    if (deviceId) params.device_id = String(deviceId)
    return request("delete_custom_eq", params)
  }

  function saveDiagnosticReport(path) {
    return request("save_diagnostic_report", { path: String(path || "") })
  }

  function setTouchControl(side, action, value) {
    return request("set_touch_control", {
      side: Number(side), action: Number(action), function: Number(value)
    })
  }

  function setHoldCycle(modes) {
    return request("set_hold_cycle", { modes: modes })
  }

  function setFeatureSwitch(feature, enabled) {
    return request("set_feature_switch", {
      feature: String(feature || ""), enabled: enabled === true
    })
  }

  function setBassLevel(level) {
    return request("set_bass_level", { level: Number(level) })
  }

  function findEarbuds(ringing, deviceId) {
    var parameters = { ringing: ringing !== false }
    var target = deviceId || (snapshot && snapshot.find_device_id)
    if (target) parameters.device_id = String(target)
    return request("find_earbuds", parameters)
  }

  onHelperPathChanged: startHelper()

  Component.onCompleted: {
    startHelper()
    updateCheckDelay.start()
  }

  Component.onDestruction: {
    stopping = true
    restartTimer.stop()
    updateCheckDelay.stop()
    updateCheckInterval.stop()
    updateCheck.running = false
    helper.running = false
  }


  Timer {
    id: restartTimer
    interval: 2000
    repeat: false
    onTriggered: {
      if (!root.stopping) {
        root.observeLifecycle("frontend_helper_restart", null)
        root.startHelper()
      }
    }
  }
  Timer {
    id: updateCheckDelay
    interval: 2500
    repeat: false
    onTriggered: root.startPluginUpdateCheck()
  }
  Timer {
    id: updateCheckInterval
    objectName: "pluginUpdateInterval"
    interval: 15 * 60 * 1000
    repeat: true
    onTriggered: root.startPluginUpdateCheck()
  }
  Process {
    id: updateCheck
    objectName: "pluginUpdateProcess"
    command: []
    stdout: SplitParser {
      onRead: function(line) { root.handlePluginUpdate(line) }
    }
  }
  Process {
    id: helper
    stdinEnabled: true
    command: []

    stdout: SplitParser {
      onRead: function(line) { root.handleLine(line) }
    }

    stderr: SplitParser {
      onRead: function(_line) {
        root.state = {
          connection: root.state.connection,
          snapshot: root.state.snapshot,
          lastResponse: root.state.lastResponse,
          lastError: "Backend process reported an error"
        }
      }
    }

    onExited: function(_exitCode) {
      if (!root.stopping) {
        root.state = {
          connection: "stopped",
          snapshot: root.state.snapshot,
          lastResponse: root.state.lastResponse,
          lastError: root.state.lastError || "Backend process stopped"
        }
        root.scheduleHelperRestart()
      }
    }
  }
}
