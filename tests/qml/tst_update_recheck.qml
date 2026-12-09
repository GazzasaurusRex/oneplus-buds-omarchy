import QtQuick
import QtTest

TestCase {
  name: "UpdateRecheck"
  Component { id: pluginService; Service {} }

  function test_rechecks_without_restarting_the_service() {
    var service = createTemporaryObject(pluginService, this)
    verify(service !== null)
    var process = findChild(service, "pluginUpdateProcess")
    var interval = findChild(service, "pluginUpdateInterval")
    compare(interval.interval, 900000)

    service.startPluginUpdateCheck()
    verify(process.running)
    verify(interval.running)
    service.lastPluginUpdateCheckMs = Date.now() - 61000
    var previousStart = service.lastPluginUpdateCheckMs
    interval.triggered()
    compare(service.lastPluginUpdateCheckMs, previousStart) // Still running.

    process.stdout.read(JSON.stringify({available:true, eligible:true,
      manual_command:"omarchy plugin update oneplus-buds.control"}))
    verify(service.pluginUpdate.available)
    process.running = false

    var recentStart = Date.now()
    service.lastPluginUpdateCheckMs = recentStart
    service.startPluginUpdateCheck()
    verify(!process.running)
    compare(service.lastPluginUpdateCheckMs, recentStart)

    service.lastPluginUpdateCheckMs = Date.now() - interval.interval
    interval.triggered()
    verify(process.running)
    verify(service.pluginUpdate.available)
    process.stdout.read(JSON.stringify({available:false, eligible:true}))
    verify(!service.pluginUpdate.available)
  }
}
