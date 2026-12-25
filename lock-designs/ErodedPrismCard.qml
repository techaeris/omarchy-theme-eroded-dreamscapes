// Eroded Dreamscapes — Centered Obsidian Prism Card Lockscreen (`my-erodedprismcard`)
// Built for Omarchy Lockscreen Explorer (io.github.sirjul1337.lock-explorer).
// Centered Void Basalt (#0D0F12) obsidian card with thin Hairline Ash (#262C36) border,
// glowing Spectral Cyan (#2CE6FF) -> Astral Violet (#C06BFF) ring around the real
// Lock Screen Explorer Avatar, crisp Chalk Bone (#F2F4F8) geometric clock, live weather,
// and luminous #2CE6FF focus password input.
// Edit here or with:
//   omarchy-shell lock editDesign my-erodedprismcard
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
  readonly property color voidBasalt: "#0D0F12"
  readonly property color deepVoid: "#07080A"
  readonly property color dustSlate: "#161A20"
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

  // 1. Softly Blurred & Darkened Void Wallpaper Backdrop
  Wallpaper {
    anchors.fill: parent
    lock: lock
    blur: 0.36
    dim: 0.48
    contrast: 0.06
    vignette: true
    vignetteTop: 0.42
    vignetteMiddle: 0.20
    vignetteBottom: 0.54
  }

  MouseArea {
    anchors.fill: parent
    hoverEnabled: true
    onClicked: { lock.wakeRequested(); lock.forcePasswordFocus() }
    onPositionChanged: lock.wakeRequested()
  }

  // 2. Minimal Obsidian Top Header Bar
  Rectangle {
    id: topBar
    anchors { top: parent.top; left: parent.left; right: parent.right }
    height: 46
    color: Qt.rgba(7 / 255, 8 / 255, 10 / 255, 0.90)

    Row {
      anchors.left: parent.left
      anchors.leftMargin: 28
      anchors.verticalCenter: parent.verticalCenter
      spacing: 10

      Text {
        text: "△"
        textFormat: Text.PlainText
        color: lock.spectralCyan
        font.family: lock.monoFont
        font.pixelSize: 15
        font.weight: Font.Bold
        anchors.verticalCenter: parent.verticalCenter
      }

      Text {
        text: "ERODED DREAMSCAPES"
        textFormat: Text.PlainText
        color: lock.chalkBone
        font.family: lock.displayFont
        font.pixelSize: 13
        font.weight: Font.Bold
        font.letterSpacing: 2.2
        anchors.verticalCenter: parent.verticalCenter
      }

      Text {
        text: "//  THE REFRACTED VOID"
        textFormat: Text.PlainText
        color: lock.spectralCyan
        font.family: lock.monoFont
        font.pixelSize: 11
        font.weight: Font.DemiBold
        font.letterSpacing: 1.8
        anchors.verticalCenter: parent.verticalCenter
      }
    }

    Text {
      anchors.right: parent.right
      anchors.rightMargin: 28
      anchors.verticalCenter: parent.verticalCenter
      text: lock.weatherDisplay.length > 0
        ? (lock.date("ddd MMM d").toUpperCase() + "  •  " + lock.weatherDisplay)
        : lock.date("dddd, MMM d, yyyy").toUpperCase()
      textFormat: Text.PlainText
      color: lock.softChalk
      font.family: lock.monoFont
      font.pixelSize: 11
      font.letterSpacing: 1.8
    }

    Rectangle {
      anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
      height: 2
      gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0.0; color: lock.spectralCyan }
        GradientStop { position: 0.5; color: lock.astralViolet }
        GradientStop { position: 1.0; color: lock.prismCoral }
      }
    }
  }

  // 3. Centered Obsidian Prism Card
  Rectangle {
    id: prismCard
    anchors.centerIn: parent
    width: Math.min(parent.width * 0.88, 484)
    height: cardCol.implicitHeight + 76
    radius: 14
    color: Qt.rgba(13 / 255, 15 / 255, 18 / 255, 0.92)
    border.width: 1
    border.color: lock.activeInput ? lock.spectralCyan : lock.hairlineAsh

    // Luminous spectral prism top edge accent
    Rectangle {
      anchors { top: parent.top; horizontalCenter: parent.horizontalCenter }
      width: parent.width * 0.64
      height: 2
      radius: 1
      gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0.0; color: "transparent" }
        GradientStop { position: 0.22; color: lock.spectralCyan }
        GradientStop { position: 0.52; color: lock.astralViolet }
        GradientStop { position: 0.78; color: lock.prismCoral }
        GradientStop { position: 1.0; color: "transparent" }
      }
    }

    // Subtle geometric inner hairline frame
    Rectangle {
      anchors.fill: parent
      anchors.margins: 10
      radius: 9
      color: "transparent"
      border.width: 1
      border.color: Qt.rgba(38 / 255, 44 / 255, 54 / 255, 0.65)
    }

    Column {
      id: cardCol
      anchors.centerIn: parent
      width: parent.width - 76
      spacing: 14

      Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: "△  THE REFRACTED VOID  //  VOL. I"
        textFormat: Text.PlainText
        color: lock.spectralCyan
        font.family: lock.monoFont
        font.pixelSize: 11
        font.weight: Font.Bold
        font.letterSpacing: 3.0
      }

      // Circular Avatar Frame with Glowing Spectral Cyan -> Astral Violet Ring
      // Uses Lockscreen Explorer's real Avatar component (binds to lock.avatarUrl,
      // falling back to initials ONLY if the avatar is unset or fails to load).
      Item {
        anchors.horizontalCenter: parent.horizontalCenter
        width: 130
        height: 130

        // Soft glowing cyan-to-violet gradient outer ring (Canvas)
        Canvas {
          id: prismRing
          anchors.fill: parent
          onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            var cx = width / 2
            var cy = height / 2

            // Outer ambient spectral glow halo
            var glowGrad = ctx.createLinearGradient(0, 0, width, height)
            glowGrad.addColorStop(0.0, "rgba(44, 230, 255, 0.34)")
            glowGrad.addColorStop(0.55, "rgba(192, 107, 255, 0.30)")
            glowGrad.addColorStop(1.0, "rgba(255, 87, 87, 0.24)")
            ctx.strokeStyle = glowGrad
            ctx.lineWidth = 7
            ctx.beginPath()
            ctx.arc(cx, cy, 59, 0, Math.PI * 2)
            ctx.stroke()

            // Crisp luminous Cyan -> Violet ring
            var ringGrad = ctx.createLinearGradient(12, 12, width - 12, height - 12)
            ringGrad.addColorStop(0.0, "#2CE6FF")
            ringGrad.addColorStop(0.58, "#C06BFF")
            ringGrad.addColorStop(1.0, "#FF5757")
            ctx.strokeStyle = ringGrad
            ctx.lineWidth = 3.2
            ctx.beginPath()
            ctx.arc(cx, cy, 55.5, 0, Math.PI * 2)
            ctx.stroke()
          }
        }

        Avatar {
          anchors.centerIn: parent
          width: 104
          height: 104
          lock: lock
          initial: lock.userName ? lock.userName.slice(0, 2).toUpperCase() : "ED"
          fillColor: lock.dustSlate
          textColor: lock.chalkBone
          fontScale: 0.34
          borderWidth: 1
          borderColor: Qt.rgba(228 / 255, 232 / 255, 239 / 255, 0.25)
          shadow: false
        }
      }

      Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: lock.userName
        textFormat: Text.PlainText
        color: lock.chalkBone
        font.family: lock.displayFont
        font.pixelSize: 22
        font.weight: Font.Bold
        font.letterSpacing: 0.6
      }

      // Crisp Geometric Chalk Bone Clock
      Row {
        visible: !lock.hideTime
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 4

        Text {
          text: lock.clock("HH")
          textFormat: Text.PlainText
          color: lock.chalkBone
          font.family: lock.displayFont
          font.pixelSize: Math.round(Style.font.baseSize * 4.4)
          font.weight: Font.Bold
          font.letterSpacing: 2
        }

        Text {
          text: ":"
          textFormat: Text.PlainText
          color: lock.spectralCyan
          font.family: lock.displayFont
          font.pixelSize: Math.round(Style.font.baseSize * 4.0)
          font.weight: Font.Bold
          anchors.verticalCenter: parent.verticalCenter
          anchors.verticalCenterOffset: -4
        }

        Text {
          text: lock.clock("mm")
          textFormat: Text.PlainText
          color: lock.softChalk
          font.family: lock.displayFont
          font.pixelSize: Math.round(Style.font.baseSize * 4.4)
          font.weight: Font.Bold
          font.letterSpacing: 2
        }
      }

      // Luminous Spectral Cyan Focus Password Field
      PasswordField {
        id: field
        lock: lock
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(parent.width, 352)
        height: 46
        radius: 8
        outlineThickness: 2
        showLockGlyph: false
        shakeOnFail: true
        textAlignment: TextInput.AlignHCenter
        placeholder: lock.tr("Enter password to unlock...")
        color: Qt.rgba(22 / 255, 26 / 255, 32 / 255, 0.94)
        textColor: lock.chalkBone
        mutedColor: lock.crackedPebble
        accentColor: lock.spectralCyan
        errorColor: lock.prismCoral
        outlineColor: lock.activeInput ? lock.spectralCyan : Qt.rgba(44 / 255, 230 / 255, 255 / 255, 0.65)
        outlineErrorColor: lock.prismCoral
      }

      Binding {
        target: field.input
        property: "color"
        value: lock.chalkBone
      }

      Text {
        anchors.horizontalCenter: parent.horizontalCenter
        opacity: lock.snapshotMode ? 0 : 0.92
        text: lock.failedAttempts > 0
          ? lock.tr(lock.failedAttempts === 1 ? "1 FAILED ATTEMPT" : "%1 FAILED ATTEMPTS").arg(lock.failedAttempts)
          : (lock.userName.toUpperCase() + "  //  REFRACTED ASH SESSION")
        textFormat: Text.PlainText
        color: lock.failedAttempts > 0 ? lock.prismCoral : lock.crackedPebble
        font.family: lock.monoFont
        font.pixelSize: Math.round(Style.font.baseSize * 0.76)
        font.letterSpacing: 1.8
      }
    }
  }

  // 4. Subtle Bottom Colophon
  Text {
    anchors.horizontalCenter: parent.horizontalCenter
    anchors.bottom: parent.bottom
    anchors.bottomMargin: 22
    text: "ERODED DREAMSCAPES  //  ORIGINAL ART BY TECHAERIS — SPECTRAL PRISM EDITION"
    textFormat: Text.PlainText
    color: Qt.rgba(255 / 255, 176 / 255, 32 / 255, 0.80)
    font.family: lock.monoFont
    font.pixelSize: 11
    font.letterSpacing: 1.8
  }
}
