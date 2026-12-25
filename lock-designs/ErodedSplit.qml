// Eroded Dreamscapes — Clean Two-Column Split-Pane Lockscreen (`my-erodedsplit`)
// Built for Omarchy Lockscreen Explorer (io.github.sirjul1337.lock-explorer).
// Two-column geometric architectural split layout:
//   - Obsidian Void top & bottom chrome bars with hairline ash borders
//   - Left pane: Right-aligned `ERODED DREAMSCAPES` / `THE REFRACTED VOID — VOLUME I` & clock
//   - Center: Thin `#2CE6FF` -> `#C06BFF` -> `#FF5757` vertical spectral accent divider
//   - Right pane: Dust Slate user card with real Lock Screen Explorer Avatar & cyan focus bar
// Edit here or with:
//   omarchy-shell lock editDesign my-erodedsplit
import QtQuick
import QtQuick.Effects
import Quickshell
import qs.Commons
import "../plugins/io.github.sirjul1337.lock-explorer/designs"

DesignBase {
  id: lock
  inputItem: field.input
  chromeRadius: 10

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

  // 1. Softly Blurred Wallpaper with Cool Obsidian Void Wash
  Wallpaper {
    anchors.fill: parent
    lock: lock
    blur: 0.42
    dim: 0.50
    contrast: 0.06
    vignette: true
    vignetteTop: 0.38
    vignetteMiddle: 0.24
    vignetteBottom: 0.52
  }

  Rectangle {
    anchors.fill: parent
    gradient: Gradient {
      GradientStop { position: 0.0; color: Qt.rgba(13 / 255, 15 / 255, 18 / 255, 0.50) }
      GradientStop { position: 0.5; color: Qt.rgba(13 / 255, 15 / 255, 18 / 255, 0.62) }
      GradientStop { position: 1.0; color: Qt.rgba(7 / 255, 8 / 255, 10 / 255, 0.74) }
    }
  }

  MouseArea {
    anchors.fill: parent
    hoverEnabled: true
    onClicked: { lock.wakeRequested(); lock.forcePasswordFocus() }
    onPositionChanged: lock.wakeRequested()
  }

  // 2. Top Obsidian Chrome Band
  Rectangle {
    id: topBand
    anchors { top: parent.top; left: parent.left; right: parent.right }
    height: 56
    color: Qt.rgba(7 / 255, 8 / 255, 10 / 255, 0.92)

    Row {
      anchors.left: parent.left
      anchors.leftMargin: 36
      anchors.verticalCenter: parent.verticalCenter
      spacing: 12

      Rectangle {
        width: 3
        height: 18
        gradient: Gradient {
          GradientStop { position: 0.0; color: lock.spectralCyan }
          GradientStop { position: 0.5; color: lock.astralViolet }
          GradientStop { position: 1.0; color: lock.prismCoral }
        }
        anchors.verticalCenter: parent.verticalCenter
      }

      Text {
        text: "SPECTRAL SPLIT  //  ERODED DREAMSCAPES"
        textFormat: Text.PlainText
        color: lock.softChalk
        font.family: lock.monoFont
        font.pixelSize: 12
        font.weight: Font.Medium
        font.letterSpacing: 2.0
        anchors.verticalCenter: parent.verticalCenter
      }
    }

    Text {
      anchors.right: parent.right
      anchors.rightMargin: 36
      anchors.verticalCenter: parent.verticalCenter
      text: lock.weatherDisplay.length > 0
        ? (lock.date("ddd, MMM d").toUpperCase() + "  •  " + lock.weatherDisplay)
        : lock.date("dddd, MMM d, yyyy").toUpperCase()
      textFormat: Text.PlainText
      color: lock.chalkBone
      font.family: lock.monoFont
      font.pixelSize: 12
      font.letterSpacing: 1.8
    }

    Rectangle {
      anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
      height: 1
      color: lock.hairlineAsh
    }
  }

  // 3. Center Two-Column Split-Pane Stage with Thin #2CE6FF -> #FF5757 Vertical Divider
  Item {
    id: stage
    anchors {
      top: topBand.bottom
      bottom: bottomBand.top
      left: parent.left
      right: parent.right
    }

    // Thin vertical gradient accent divider (#2CE6FF -> #C06BFF -> #FF5757)
    Item {
      id: centerDivider
      anchors.horizontalCenter: parent.horizontalCenter
      anchors.horizontalCenterOffset: -Math.round(stage.width * 0.02)
      anchors.verticalCenter: parent.verticalCenter
      width: 14
      height: Math.min(stage.height * 0.72, 460)

      // Soft spectral glow behind the hairline
      Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        width: 8
        height: parent.height
        radius: 4
        opacity: 0.16
        gradient: Gradient {
          GradientStop { position: 0.0; color: "transparent" }
          GradientStop { position: 0.15; color: lock.spectralCyan }
          GradientStop { position: 0.50; color: lock.astralViolet }
          GradientStop { position: 0.85; color: lock.prismCoral }
          GradientStop { position: 1.0; color: "transparent" }
        }
      }

      // Crisp 2px vertical accent bar
      Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        width: 2
        height: parent.height
        gradient: Gradient {
          GradientStop { position: 0.0; color: "transparent" }
          GradientStop { position: 0.12; color: lock.spectralCyan }
          GradientStop { position: 0.50; color: lock.astralViolet }
          GradientStop { position: 0.88; color: lock.prismCoral }
          GradientStop { position: 1.0; color: "transparent" }
        }
      }

      // Center geometric prism diamond node
      Rectangle {
        anchors.centerIn: parent
        width: 8
        height: 8
        rotation: 45
        color: lock.spectralCyan
        border.width: 1
        border.color: lock.chalkBone
      }
    }

    // LEFT PANE: Right-Aligned Geometric Title & Clock
    Column {
      id: leftPane
      anchors.right: centerDivider.left
      anchors.rightMargin: Math.round(Math.max(36, Math.min(72, stage.width * 0.042)))
      anchors.verticalCenter: parent.verticalCenter
      spacing: 10

      Text {
        anchors.right: parent.right
        text: "ERODED DREAMSCAPES"
        textFormat: Text.PlainText
        color: lock.chalkBone
        font.family: lock.displayFont
        font.pixelSize: Math.round(Style.font.baseSize * 2.55)
        font.weight: Font.Black
        font.letterSpacing: 3.0
      }

      Text {
        anchors.right: parent.right
        text: "THE REFRACTED VOID — VOLUME I"
        textFormat: Text.PlainText
        color: lock.spectralCyan
        font.family: lock.monoFont
        font.pixelSize: Math.round(Style.font.baseSize * 0.86)
        font.weight: Font.Bold
        font.letterSpacing: 3.6
      }

      Text {
        visible: !lock.hideTime
        anchors.right: parent.right
        topPadding: 12
        text: lock.clock("HH:mm")
        textFormat: Text.PlainText
        color: lock.chalkBone
        font.family: lock.displayFont
        font.pixelSize: Math.round(Style.font.baseSize * 5.4)
        font.weight: Font.Bold
        font.letterSpacing: 3
      }

      Text {
        visible: !lock.hideTime
        anchors.right: parent.right
        text: (lock.date("dddd") + "  •  " + lock.date("MMMM d, yyyy")).toUpperCase()
        textFormat: Text.PlainText
        color: lock.softChalk
        font.family: lock.monoFont
        font.pixelSize: Math.round(Style.font.baseSize * 0.84)
        font.letterSpacing: 2.0
      }

      Text {
        anchors.right: parent.right
        topPadding: 6
        text: "ORIGINAL ART BY TECHAERIS — SPECTRAL PRISM EDITION"
        textFormat: Text.PlainText
        color: lock.refractorAmber
        font.family: lock.monoFont
        font.pixelSize: Math.round(Style.font.baseSize * 0.74)
        font.letterSpacing: 1.6
      }
    }

    // RIGHT PANE: Dust Slate User Card with Real Avatar & Spectral Focus Bar
    Rectangle {
      id: userTile
      anchors.left: centerDivider.right
      anchors.leftMargin: Math.round(Math.max(36, Math.min(72, stage.width * 0.042)))
      anchors.verticalCenter: parent.verticalCenter
      width: Math.min(454, Math.round(stage.width * 0.36))
      height: tileCol.implicitHeight + 56
      radius: 12
      color: Qt.rgba(22 / 255, 26 / 255, 32 / 255, 0.92)
      border.width: 1
      border.color: lock.activeInput ? lock.spectralCyan : lock.hairlineAsh

      Column {
        id: tileCol
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        anchors.margins: 28
        spacing: 18

        Row {
          spacing: 18

          // Real Lock Screen Explorer Avatar with luminous cyan/violet ring
          Item {
            width: 86
            height: 86

            Canvas {
              anchors.fill: parent
              onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                var grad = ctx.createLinearGradient(0, 0, width, height)
                grad.addColorStop(0.0, "#2CE6FF")
                grad.addColorStop(0.55, "#C06BFF")
                grad.addColorStop(1.0, "#FF5757")
                ctx.strokeStyle = grad
                ctx.lineWidth = 2.6
                ctx.beginPath()
                ctx.arc(width / 2, height / 2, 41, 0, Math.PI * 2)
                ctx.stroke()
              }
            }

            Avatar {
              anchors.centerIn: parent
              width: 76
              height: 76
              lock: lock
              initial: lock.userName ? lock.userName.slice(0, 2).toUpperCase() : "ED"
              fillColor: lock.voidBasalt
              textColor: lock.chalkBone
              fontScale: 0.36
              borderWidth: 0
              shadow: false
            }
          }

          Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 5

            Text {
              text: lock.userName
              textFormat: Text.PlainText
              color: lock.chalkBone
              font.family: lock.displayFont
              font.pixelSize: 23
              font.weight: Font.Bold
            }

            Row {
              spacing: 8
              Rectangle {
                width: 8
                height: 8
                radius: 4
                anchors.verticalCenter: parent.verticalCenter
                color: lock.failedAttempts > 0 ? lock.prismCoral : lock.prismEmerald
              }
              Text {
                text: lock.fingerprintConfigured
                  ? lock.fingerprintHint(lock.tr("Biometric Ready"))
                  : "Refracted Ash  •  Locked"
                textFormat: Text.PlainText
                color: lock.crackedPebble
                font.family: lock.monoFont
                font.pixelSize: 12
                font.letterSpacing: 1.0
              }
            }
          }
        }

        PasswordField {
          id: field
          lock: lock
          width: parent.width
          height: 46
          radius: 8
          outlineThickness: 2
          showLockGlyph: true
          shakeOnFail: true
          textAlignment: TextInput.AlignLeft
          placeholder: lock.tr("Enter password to unlock...")
          color: Qt.rgba(7 / 255, 8 / 255, 10 / 255, 0.94)
          textColor: lock.chalkBone
          mutedColor: lock.crackedPebble
          accentColor: lock.spectralCyan
          errorColor: lock.prismCoral
          outlineColor: lock.activeInput ? lock.spectralCyan : Qt.rgba(44 / 255, 230 / 255, 255 / 255, 0.58)
          outlineErrorColor: lock.prismCoral
        }

        Binding {
          target: field.input
          property: "color"
          value: lock.chalkBone
        }

        Row {
          width: parent.width
          spacing: 10
          opacity: lock.snapshotMode ? 0 : 0.94

          Rectangle {
            width: 24
            height: 4
            radius: 2
            anchors.verticalCenter: parent.verticalCenter
            gradient: Gradient {
              orientation: Gradient.Horizontal
              GradientStop { position: 0.0; color: lock.failedAttempts > 0 ? lock.prismCoral : lock.spectralCyan }
              GradientStop { position: 1.0; color: lock.failedAttempts > 0 ? lock.refractorAmber : lock.astralViolet }
            }
          }

          Text {
            text: lock.failedAttempts > 0
              ? lock.tr(lock.failedAttempts === 1 ? "1 FAILED ATTEMPT" : "%1 FAILED ATTEMPTS").arg(lock.failedAttempts)
              : "PRESS ENTER TO UNLOCK SESSION"
            textFormat: Text.PlainText
            color: lock.failedAttempts > 0 ? lock.prismCoral : lock.crackedPebble
            font.family: lock.monoFont
            font.pixelSize: 11
            font.letterSpacing: 1.8
          }
        }
      }
    }
  }

  // 4. Bottom Obsidian Chrome Band
  Rectangle {
    id: bottomBand
    anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
    height: 50
    color: Qt.rgba(7 / 255, 8 / 255, 10 / 255, 0.94)

    Rectangle {
      anchors { top: parent.top; left: parent.left; right: parent.right }
      height: 1
      color: lock.hairlineAsh
    }

    Text {
      anchors.left: parent.left
      anchors.leftMargin: 36
      anchors.verticalCenter: parent.verticalCenter
      text: "ORIGINAL ART BY TECHAERIS  —  SPECTRAL PRISM EDITION"
      textFormat: Text.PlainText
      color: lock.refractorAmber
      font.family: lock.monoFont
      font.pixelSize: 11
      font.letterSpacing: 1.6
    }

    Text {
      anchors.right: parent.right
      anchors.rightMargin: 36
      anchors.verticalCenter: parent.verticalCenter
      text: "REFRACTED ASH  //  SPLIT-PANE"
      textFormat: Text.PlainText
      color: lock.spectralCyan
      font.family: lock.monoFont
      font.pixelSize: 11
      font.letterSpacing: 2.0
    }
  }
}
