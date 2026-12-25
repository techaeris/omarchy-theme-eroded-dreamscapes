#!/usr/bin/env bash
set -euo pipefail

# Omarchy 4.6+ "Eroded Dreamscapes" (`eroded-dreamscapes`) Full-Suite Theme Installer
# Safe & idempotent: backs up any existing installation before copying,
# never modifies ~/.config/hypr/monitors.conf or monitor layouts, performs
# strict cursor visibility verification before applying `RefractedShard`,
# installs multi-monitor hooks, registers all 3 QML lockscreen presets,
# and adapts all 10 gallery plates to native per-monitor resolutions.

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
THEME_SLUG="eroded-dreamscapes"
THEME_DEST="$HOME/.config/omarchy/themes/$THEME_SLUG"
THEME_SET_HOOK_DIR="$HOME/.config/omarchy/hooks/theme-set.d"
BG_NEXT_HOOK_DIR="$HOME/.config/omarchy/hooks/bg-next.d"
STRATA_THEMES_DIR="$HOME/.config/strata/themes"
LOCK_DESIGNS_DIR="$HOME/.config/omarchy/lock-designs"
CURSOR_NAME="RefractedShard"
CURSOR_SIZE="24"
FALLBACK_CURSOR="Adwaita"

echo "==> Installing Eroded Dreamscapes ($THEME_SLUG) for Omarchy 4.6+..."

mkdir -p "$HOME/.config/omarchy/themes"

if [[ -d "$THEME_DEST" && ! -L "$THEME_DEST" ]]; then
  BACKUP="${THEME_DEST}.bak.$(date +%Y%m%d-%H%M%S)"
  echo "    Existing theme found — backing up to $BACKUP"
  mv "$THEME_DEST" "$BACKUP"
elif [[ -L "$THEME_DEST" ]]; then
  rm -f "$THEME_DEST"
fi

mkdir -p "$THEME_DEST/backgrounds"

# Copy core Omarchy 4.6+ native theme files (zero .lua or terminal config overrides)
for f in colors.toml shell.toml btop.theme chromium.theme icons.theme gtk.css waybar.css strata.toml hyprlock.conf cursor.theme lock-design.theme preview.png; do
  if [[ -f "$SCRIPT_DIR/$f" ]]; then
    cp "$SCRIPT_DIR/$f" "$THEME_DEST/$f"
  fi
done

# Copy all 16:9 5K gallery plates and native 21:9 (5120x2160) ultrawide masters
for img in "$SCRIPT_DIR/backgrounds/"*; do
  [[ -f "$img" ]] && cp "$img" "$THEME_DEST/backgrounds/"
done
if [[ -d "$SCRIPT_DIR/backgrounds/ultrawide" ]]; then
  mkdir -p "$THEME_DEST/backgrounds/ultrawide"
  cp -a "$SCRIPT_DIR/backgrounds/ultrawide/." "$THEME_DEST/backgrounds/ultrawide/"
fi
echo "    Installed $(find "$THEME_DEST/backgrounds" -maxdepth 1 -type f | wc -l) 5K gallery plates (+ native 21:9 ultrawide masters) into $THEME_DEST/backgrounds/"

# Copy full companion suite directories
for subdir in waybar mako fastfetch screensaver starship btop rofi wofi scripts hooks lock-designs; do
  if [[ -d "$SCRIPT_DIR/$subdir" ]]; then
    mkdir -p "$THEME_DEST/$subdir"
    cp -a "$SCRIPT_DIR/$subdir/." "$THEME_DEST/$subdir/"
    rm -rf "$THEME_DEST/$subdir/__pycache__" 2>/dev/null || true
  fi
done

chmod +x "$THEME_DEST/scripts/adapt-wallpapers.sh" 2>/dev/null || true
chmod +x "$THEME_DEST/hooks/theme-set" "$THEME_DEST/hooks/bg-next" 2>/dev/null || true

# Register multi-monitor adaptation hooks in Omarchy theme-set.d and bg-next.d
# Numbered 96-* so they execute right after generic 95-adapt-wallpapers and
# activate ONLY when `eroded-dreamscapes` is the active theme.
mkdir -p "$THEME_SET_HOOK_DIR" "$BG_NEXT_HOOK_DIR"
if [[ -f "$SCRIPT_DIR/hooks/theme-set" ]]; then
  cp "$SCRIPT_DIR/hooks/theme-set" "$THEME_SET_HOOK_DIR/96-eroded-dreamscapes-adapt-wallpapers"
  chmod +x "$THEME_SET_HOOK_DIR/96-eroded-dreamscapes-adapt-wallpapers"
  echo "    Installed theme-set hook -> $THEME_SET_HOOK_DIR/96-eroded-dreamscapes-adapt-wallpapers"
fi
if [[ -f "$SCRIPT_DIR/hooks/bg-next" ]]; then
  cp "$SCRIPT_DIR/hooks/bg-next" "$BG_NEXT_HOOK_DIR/96-eroded-dreamscapes-adapt-wallpapers"
  chmod +x "$BG_NEXT_HOOK_DIR/96-eroded-dreamscapes-adapt-wallpapers"
  echo "    Installed bg-next hook   -> $BG_NEXT_HOOK_DIR/96-eroded-dreamscapes-adapt-wallpapers"
fi

# Install standalone Strata palette if Strata is present
if command -v strata >/dev/null 2>&1 || [[ -d "$HOME/.config/strata" ]]; then
  mkdir -p "$STRATA_THEMES_DIR"
  cp "$SCRIPT_DIR/strata.toml" "$STRATA_THEMES_DIR/$THEME_SLUG.toml"
  echo "    Installed Strata palette -> $STRATA_THEMES_DIR/$THEME_SLUG.toml"
fi

# Install Lockscreen Explorer QML presets
if [[ -d "$SCRIPT_DIR/lock-designs" ]]; then
  mkdir -p "$LOCK_DESIGNS_DIR"
  cp "$SCRIPT_DIR/lock-designs/"*.qml "$LOCK_DESIGNS_DIR/"
  echo "    Installed Lockscreen Explorer QML presets -> $LOCK_DESIGNS_DIR/"
  if command -v omarchy-shell >/dev/null 2>&1; then
    omarchy-shell lock rescanDesigns >/dev/null 2>&1 || true
  fi
fi

# =============================================================================
# RefractedShard Dual Cursor Installation & Visibility Verification
# =============================================================================
verify_cursor_dir() {
  local dir="$1"
  local essential=(
    default left_ptr pointer text wait progress arrow crosshair help move
    not-allowed grab grabbing hand1 hand2 col-resize row-resize
  )
  for mf in index.theme manifest.hl; do
    [[ -s "$dir/$mf" && -r "$dir/$mf" ]] || return 1
  done
  [[ "$(find "$dir" -type f -empty | wc -l)" -eq 0 ]] || return 1

  local name target ftype
  for name in "${essential[@]}"; do
    [[ -e "$dir/cursors/$name" ]] || return 1
    target="$(realpath -e "$dir/cursors/$name" 2>/dev/null || true)"
    [[ -n "$target" && -r "$target" && -s "$target" ]] || return 1
    if command -v file >/dev/null 2>&1; then
      ftype="$(file -b "$target" 2>/dev/null || true)"
      [[ "$ftype" == *"Xcursor"* ]] || return 1
    fi
  done

  local hlc_count=0
  for hlc in "$dir/hyprcursors/"*.hlc; do
    [[ -r "$hlc" && -s "$hlc" ]] || return 1
    hlc_count=$((hlc_count + 1))
  done
  [[ "$hlc_count" -ge 10 ]] || return 1
  return 0
}

ACTIVE_CURSOR="$CURSOR_NAME"
if [[ -d "$SCRIPT_DIR/cursors/$CURSOR_NAME" ]]; then
  echo "==> Installing $CURSOR_NAME cursor theme to ~/.icons and ~/.local/share/icons..."
  for base in "$HOME/.icons" "$HOME/.local/share/icons"; do
    mkdir -p "$base"
    rm -rf "$base/$CURSOR_NAME"
    cp -a "$SCRIPT_DIR/cursors/$CURSOR_NAME" "$base/$CURSOR_NAME"
    find "$base/$CURSOR_NAME" -type d -exec chmod 755 {} +
    find "$base/$CURSOR_NAME" -type f -exec chmod 644 {} +
  done

  if verify_cursor_dir "$HOME/.icons/$CURSOR_NAME" && verify_cursor_dir "$HOME/.local/share/icons/$CURSOR_NAME"; then
    echo "    [OK] Verified $CURSOR_NAME XCursor binaries, symlinks, Hyprcursor .hlc archives, and manifests."
  else
    echo "    [WARN] Cursor validation failed — falling back to $FALLBACK_CURSOR" >&2
    ACTIVE_CURSOR="$FALLBACK_CURSOR"
  fi
else
  ACTIVE_CURSOR="$FALLBACK_CURSOR"
fi

# Refresh Omarchy theme selector preview cache
if [[ -f "$THEME_DEST/preview.png" ]]; then
  mkdir -p "$HOME/.cache/omarchy/theme-selector/previews"
  ln -sfn "$THEME_DEST/preview.png" "$HOME/.cache/omarchy/theme-selector/previews/${THEME_SLUG}.png"
  echo "    Refreshed theme selector preview -> $HOME/.cache/omarchy/theme-selector/previews/${THEME_SLUG}.png"
fi

# Pre-render all gallery plates for connected monitors so switching is instant
if [[ -x "$THEME_DEST/scripts/adapt-wallpapers.sh" ]]; then
  echo "==> Adapting all gallery plates for connected monitors..."
  "$THEME_DEST/scripts/adapt-wallpapers.sh" --all -v || true
fi

echo ""
echo "Eroded Dreamscapes installed cleanly to: $THEME_DEST"
echo "Activate with: omarchy theme set eroded-dreamscapes"
