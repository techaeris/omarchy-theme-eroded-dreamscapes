// Eroded Dreamscapes — Full-Bleed Dark Starfield Void Wash Lockscreen (`my-erodedvoidwash`)
// Built for Omarchy Lockscreen Explorer (io.github.sirjul1337.lock-explorer).
// Full-bleed dark starfield/void background over the active wallpaper with centered
// geometric Chalk Bone clock, real Lock Screen Explorer Avatar badge, and minimal
// hairline Spectral Cyan -> Astral Violet -> Prism Coral password bar.
// Edit here or with:
//   omarchy-shell lock editDesign my-erodedvoidwash
import QtQuick
import QtQuick.Effects
import Quickshell
import qs.Commons
import "../plugins/io.github.sirjul1337.lock-explorer/designs"

DesignBase {
  id: lock
  inputItem: field.input
  chromeRadius: 12

  // Refracted Ash Palette
  readonly property color basaltWash: Qt.rgba(13 / 255, 15 / 255, 18 / 255, 0.78)
  readonly property color slateWash: Qt.rgba(22 / 255, 26 / 255, 32 / 255, 0.88)
  readonly property color deepVoidWash: Qt.rgba(7 / 255, 8 / 255, 10 / 255, 0.82)
  readonly property color hairlineAsh: "#262C36"
  readonly property color softChalk: "#E4E8EF"
  readonly property color chalkBone: "#F2F4F8"
  readonly property color crackedPebble: "#8B94A3"
  readonly property color spectralCyan: "#2CE6FF"
  readonly property color astralViolet: "#C06BFF"
  readonly property color prismCoral: "#FF5757"
  readonly property color refractorAmber: "#FFB020"
  readonly property color prismEmerald: "#34E89E"

  readonly property string displayFont: {
    var fams = Qt.fontFamilies()
    var preferred = ["Montserrat", "Commissioner", "Adwaita Sans", "Noto Sans", "Liberation Sans"]
    for (var i = 0; i < preferred.length; i++) {
      if (fams.indexOf(preferred[i]) !== -1) return preferred[i]
    }
    return "sans-serif"
  }

  readonly property string monoFont: {
    var fams = Qt.fontFamilies()
    var preferred = ["JetBrainsMono Nerd Font", "Adwaita Mono", "Liberation Mono", "DejaVu Sans Mono"]
    for (var i = 0; i < preferred.length; i++) {
      if (fams.indexOf(preferred[i]) !== -1) return preferred[i]
    }
    return "monospace"
  }

  property bool useImperial: true

  function parseWeatherUnit(jsonText) {
    try {
      var cfg = JSON.parse(jsonText)
      if (cfg && Array.isArray(cfg.plugins)) {
        for (var i = 0; i < cfg.plugins.length; i++) {
          var p = cfg.plugins[i]
          if (p && p.id === "io.github.sirjul1337.lock-explorer" && typeof p.weatherUnit === "string") {
            var pu = p.weatherUnit.toLowerCase()
            if (pu === "metric" || pu === "c") return false
            if (pu === "imperial" || pu === "f") return true
          }
        }
      }
    } catch (e) {}
    return true
  }

  CappedFile {
    path: Quickshell.env("HOME") + "/.config/omarchy/shell.json"
    maxBytes: 65536
    onLoaded: lock.useImperial = lock.parseWeatherUnit(text())
  }

  LiveWeather {
    id: weather
    lock: lock
  }

  readonly property string weatherTemp: weather.current
    ? (lock.useImperial ? weather.current.temp_F + "°F" : weather.current.temp_C + "°C")
    : ""
  readonly property string weatherDisplay: weatherTemp.length > 0
    ? (weather.condition.length > 0 ? weatherTemp + "  •  " + weather.condition.toUpperCase() : weatherTemp)
    : ""

  readonly property bool activeInput: lock.authenticatingPassword || lock.passwordText.length > 0

  // 1. Full-Bleed Dark Starfield / Void Backdrop
  Wallpaper {
    anchors.fill: parent
    lock: lock
    blur: 0.14
    dim: 0.36
    contrast: 0.06
    vignette: true
    vignetteTop: 0.34
    vignetteMiddle: 0.16
    vignetteBottom: 0.56
  }

  // Subtle cosmic starfield + deep void atmospheric overlay
  Canvas {
    anchors.fill: parent
    opacity: 0.72
    onPaint: {
      var ctx = getContext("2d")
      ctx.clearRect(0, 0, width, height)

      // Cool obsidian depth wash with faint refracted spectral mist
      var grad = ctx.createLinearGradient(0, 0, width, height)
      grad.addColorStop(0.0, "rgba(7, 8, 10, 0.52)")
      grad.addColorStop(0.45, "rgba(44, 230, 255, 0.05)")
      grad.addColorStop(0.68, "rgba(192, 107, 255, 0.05)")
      grad.addColorStop(1.0, "rgba(7, 8, 10, 0.68)")
      ctx.fillStyle = grad
      ctx.fillRect(0, 0, width, height)

      // Deterministic crisp starfield specks across the void
      var seed = 424242
      function rand() {
        seed = (seed * 1664525 + 1013904223) % 4294967296
        return seed / 4294967296
      }
      var count = 130
      for (var i = 0; i < count; i++) {
        var sx = rand() * width
        var sy = rand() * height
        var sr = 0.6 + rand() * 1.4
        var sa = 0.18 + rand() * 0.55
        var pick = rand()
        if (pick < 0.12) ctx.fillStyle = "rgba(44, 230, 255, " + sa.toFixed(2) + ")"
        else if (pick < 0.20) ctx.fillStyle = "rgba(192, 107, 255, " + sa.toFixed(2) + ")"
        else if (pick < 0.25) ctx.fillStyle = "rgba(255, 176, 32, " + sa.toFixed(2) + ")"
        else ctx.fillStyle = "rgba(242, 244, 248, " + sa.toFixed(2) + ")"
        ctx.beginPath()
        ctx.arc(sx, sy, sr, 0, Math.PI * 2)
        ctx.fill()
      }
    }
  }

  MouseArea {
    anchors.fill: parent
    hoverEnabled: true
    onClicked: { lock.wakeRequested(); lock.forcePasswordFocus() }
    onPositionChanged: lock.wakeRequested()
  }

  // 2. Minimal Floating Top Date & Weather Hairline Pill
  Rectangle {
    visible: !lock.hideTime
    anchors.horizontalCenter: parent.horizontalCenter
    anchors.top: parent.top
    anchors.topMargin: Math.round(Math.max(32, parent.height * 0.05))
    height: 36
    width: topRow.implicitWidth + 34
    radius: 6
    color: lock.basaltWash
    border.width: 1
    border.color: lock.hairlineAsh

    Row {
      id: topRow
      anchors.centerIn: parent
      spacing: 12

      Text {
        text: "△"
        textFormat: Text.PlainText
        color: lock.activeInput ? lock.spectralCyan : lock.astralViolet
        font.family: lock.monoFont
        font.pixelSize: 12
        font.weight: Font.Bold
        anchors.verticalCenter: parent.verticalCenter
      }

      Text {
        text: lock.weatherDisplay.length > 0
          ? (lock.date("dddd, MMMM d").toUpperCase() + "  •  " + lock.weatherDisplay)
          : lock.date("dddd, MMMM d, yyyy").toUpperCase()
        textFormat: Text.PlainText
        color: lock.softChalk
        font.family: lock.monoFont
        font.pixelSize: 12
        font.letterSpacing: 2.0
        anchors.verticalCenter: parent.verticalCenter
      }
    }
  }

  // 3. Centered Geometric Clock
  Column {
    id: clockBlock
    visible: !lock.hideTime
    anchors.horizontalCenter: parent.horizontalCenter
    anchors.verticalCenter: parent.verticalCenter
    anchors.verticalCenterOffset: -Math.round(parent.height * 0.09)
    spacing: 12

    Text {
      anchors.horizontalCenter: parent.horizontalCenter
      text: lock.clock("HH:mm")
      textFormat: Text.PlainText
      color: lock.chalkBone
      font.family: lock.displayFont
      font.pixelSize: Math.round(Style.font.baseSize * 8.4)
      font.weight: Font.Bold
      font.letterSpacing: 6
      lineHeight: 0.90
      style: Text.Outline
      styleColor: Qt.rgba(7 / 255, 8 / 255, 10 / 255, 0.78)
    }

    Rectangle {
      anchors.horizontalCenter: parent.horizontalCenter
      width: 260
      height: 2
      gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0.0; color: "transparent" }
        GradientStop { position: 0.22; color: lock.spectralCyan }
        GradientStop { position: 0.50; color: lock.astralViolet }
        GradientStop { position: 0.78; color: lock.prismCoral }
        GradientStop { position: 1.0; color: "transparent" }
      }
    }

    Text {
      anchors.horizontalCenter: parent.horizontalCenter
      text: "ERODED DREAMSCAPES  //  THE REFRACTED VOID"
      textFormat: Text.PlainText
      color: lock.spectralCyan
      font.family: lock.monoFont
      font.pixelSize: 12
      font.weight: Font.DemiBold
      font.letterSpacing: 3.4
    }
  }

  // 4. Lower-Center Real Avatar Badge & Minimal Hairline Password Bar
  Column {
    anchors.horizontalCenter: parent.horizontalCenter
    anchors.bottom: parent.bottom
    anchors.bottomMargin: Math.round(Math.max(64, parent.height * 0.11))
    spacing: 14

    Row {
      anchors.horizontalCenter: parent.horizontalCenter
      spacing: 14

      Avatar {
        width: 50
        height: 50
        lock: lock
        initial: lock.userName ? lock.userName.slice(0, 2).toUpperCase() : "ED"
        fillColor: lock.slateWash
        textColor: lock.chalkBone
        fontScale: 0.34
        borderWidth: 2
        borderColor: lock.activeInput ? lock.spectralCyan : lock.astralViolet
        shadow: true
        shadowOffset: 4
      }

      Text {
        text: lock.userName
        textFormat: Text.PlainText
        color: lock.chalkBone
        font.family: lock.displayFont
        font.pixelSize: 20
        font.weight: Font.Bold
        anchors.verticalCenter: parent.verticalCenter
      }
    }

    // Minimal Hairline Password Bar with luminous spectral underline
    Item {
      anchors.horizontalCenter: parent.horizontalCenter
      width: 356
      height: 46

      PasswordField {
        id: field
        lock: lock
        anchors.fill: parent
        radius: 4
        outlineThickness: 1
        showLockGlyph: false
        shakeOnFail: true
        textAlignment: TextInput.AlignHCenter
        placeholder: lock.tr("Enter Password")
        color: lock.deepVoidWash
        textColor: lock.chalkBone
        mutedColor: lock.crackedPebble
        accentColor: lock.spectralCyan
        errorColor: lock.prismCoral
        outlineColor: lock.activeInput
          ? Qt.rgba(44 / 255, 230 / 255, 255 / 255, 0.72)
          : Qt.rgba(38 / 255, 44 / 255, 54 / 255, 0.90)
        outlineErrorColor: lock.prismCoral
      }

      // Razor-thin spectral hairline along bottom edge
      Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: 2
        gradient: Gradient {
          orientation: Gradient.Horizontal
          GradientStop { position: 0.0; color: lock.spectralCyan }
          GradientStop { position: 0.52; color: lock.astralViolet }
          GradientStop { position: 1.0; color: lock.prismCoral }
        }
      }
    }

    Binding {
      target: field.input
      property: "color"
      value: lock.chalkBone
    }

    Text {
      anchors.horizontalCenter: parent.horizontalCenter
      opacity: lock.snapshotMode ? 0 : 0.90
      text: lock.failedAttempts > 0
        ? lock.tr(lock.failedAttempts === 1 ? "1 FAILED ATTEMPT" : "%1 FAILED ATTEMPTS").arg(lock.failedAttempts)
        : "PRESS ENTER TO UNLOCK  •  ORIGINAL ART BY TECHAERIS"
      textFormat: Text.PlainText
      color: lock.failedAttempts > 0 ? lock.prismCoral : lock.refractorAmber
      font.family: lock.monoFont
      font.pixelSize: 11
      font.letterSpacing: 2.0
    }
  }
}
