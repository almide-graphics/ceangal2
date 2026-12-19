# Sourced by the build and packaging scripts: the app's settings (APP_DIR,
# APP_ID, APP_NAME, … — docs/adr/0006) from its almide-ui.toml. The Almide UI
# CLI sets them when it runs a script; run on its own, a script builds
# $ALMIDE_UI_APP (a directory with almide-ui.toml, default apps/playground).
if [ -z "${APP_DIR:-}" ]; then
  _sdk="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  _app="${ALMIDE_UI_APP:-$_sdk/apps/playground}"
  [ -d "$_app" ] || _app="$_sdk/apps/$_app"
  eval "$("$_sdk/tools/almdui" env --app "$_app")"
  unset _sdk _app
fi

# Copy every asset directory (APP_ASSETS, one per line, the app's first)
# into $1; an app's file wins over the framework's of the same name.
app_copy_assets() {
  local d IFS=$'\n'
  mkdir -p "$1"
  for d in $APP_ASSETS; do [ -d "$d" ] && cp -Rn "$d/." "$1/"; done
  return 0
}

# Make sure $APP_STORE has the icons (tools/app_icons.py keeps existing ones).
app_icons() {
  [ -f "$APP_STORE/icon-1024.png" ] && [ -d "$APP_STORE/android" ] && [ -d "$APP_STORE/windows" ] \
    && [ -d "$APP_STORE/linux/icons" ] && [ -d "$APP_STORE/web" ] && [ -f "$APP_STORE/ios/AppIcon-1024.png" ] && return 0
  python3 -c 'import PIL' 2>/dev/null || python3 -m pip install --quiet --user pillow 2>/dev/null \
    || python3 -m pip install --quiet --user --break-system-packages pillow
  python3 "$ALMIDE_UI_SDK/tools/app_icons.py"
}

# The export the web host calls into (docs/abi.md §2), added to a copy of the
# app's entry (ADR 0024), so apps do not write it. It goes through the app's
# own `import almide_ui [as x]`: imports must come first, so none can be
# added at the end. An entry that already has it (an app still on the
# runtime module) is left alone.
app_add_export() {
  local entry="$1" as
  grep -q 'almide_ui_event' "$entry" && return 0
  grep -qE '^import almide_ui([[:space:]]|$)' "$entry" || return 0
  as="$(sed -nE 's/^import almide_ui as ([A-Za-z_][A-Za-z0-9_]*)[[:space:]]*$/\1/p' "$entry" | head -1)"
  [ -n "$as" ] || as=almide_ui
  printf '\n@export(wasm, "almide_ui_event")\neffect fn almide_ui_event(kind: Int, a: Int, b: Int, x: Float, y: Float, z: Float, w: Float) -> Int =\n  %s.dispatch(kind, a, b, x, y, z, w)!\n' "$as" >> "$entry"
}

# A build directory for the app ($1 names it: a target / OS tag): links to
# its sources and native modules and an almide.toml whose dependency paths
# are absolute — almide copies [native-deps] specs verbatim into a Cargo
# project elsewhere. Extra [native-deps] lines come as $2. Prints the path.
app_build_dir() {
  local sdk build entry_dir
  # Cargo on Windows wants native paths (git-bash gives /d/a/…).
  sdk="$(cygpath -m "$ALMIDE_UI_SDK" 2>/dev/null || echo "$ALMIDE_UI_SDK")"
  build="$ALMIDE_UI_SDK/out/build/$APP_KEY-$1"
  rm -rf "$build"; mkdir -p "$build"
  entry_dir="$(dirname "$APP_ENTRY")"
  # A copy, not a link: almide resolves the entry's links before it looks
  # for almide.toml, and through a link the app's own manifest (without
  # these [native-deps]) would govern the build.
  mkdir -p "$(dirname "$build/$entry_dir")"
  cp -R "$APP_DIR/$entry_dir" "$build/$entry_dir"
  app_add_export "$build/$APP_ENTRY"
  # An app with its own native modules grants them too ("." is this package).
  local own=""
  [ -n "$APP_NATIVE_DIR" ] && { ln -s "$APP_NATIVE_DIR" "$build/native"; own=', "."'; }
  cat > "$build/almide.toml" <<TOML
[package]
name = "$APP_KEY"
version = "$APP_VERSION"

[dependencies]
almide_ui = { path = "$sdk/almide_ui" }
snaidhm = { path = "$sdk/snaidhm" }

[permissions]
native = ["almide_ui", "snaidhm"$own]

[permissions.of.almide_ui]
native = ["snaidhm"$own]

[native-deps]
$APP_NATIVE_DEPS
${2:-}
TOML
  echo "$build"
}
