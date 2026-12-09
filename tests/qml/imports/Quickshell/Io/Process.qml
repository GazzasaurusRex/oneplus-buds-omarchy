import QtQuick
QtObject {
  property bool running: false
  property bool stdinEnabled: false
  property var command
  property QtObject stdout
  property QtObject stderr
  signal exited(int exitCode)
  function write(value) {}
}
