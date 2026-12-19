# Getting started

## Install

macOS and Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/almide/almide-ui/main/install.sh | sh
```

Windows (PowerShell; the builds also need [Git for Windows](https://git-scm.com/download/win),
whose bash runs the build scripts):

```powershell
irm https://raw.githubusercontent.com/almide/almide-ui/main/install.ps1 | iex
```

Both put `almide_ui` in `~/.almdui/bin`. `ALMIDE_UI_VERSION=0.2.0` installs a
given release instead of the latest.

You also need [Rust](https://rustup.rs) (every native build is a Rust
build) and [Node.js](https://nodejs.org) 20 or later (the web build's
checks). The Almide compiler comes by itself: each framework version pins
one and downloads it on first use.

`almdui doctor` lists what each platform needs on this machine and how
to get what is missing:

```console
$ almdui doctor
common
  ok       Almide 0.71.3 (tools/almide downloads it)
  ok       cargo (Rust)
  …
ios
  ok       Xcode
  missing  Rust target aarch64-apple-ios-sim
           → rustup target add aarch64-apple-ios-sim
```

## Make an app

```sh
almdui new hello
cd hello
almdui dev
```

`almdui new` writes:

```
hello/
  almide-ui.toml                 the app's identity and settings
  src/main.almd                the app: a counter
  .github/workflows/app.yml    CI: every platform built on each push
  README.md
  .gitignore
```

`almdui dev` builds the web version, serves it at
<http://localhost:8000> and rebuilds when you save: the page reloads by
itself, and a build error shows on the page until you fix it.

`src/main.almd`:

```almide
import almide_ui as ui

var count = 0

fn bump() -> Unit = { count = count + 1 }

fn view() -> ui.View =
  ui.column([
    ui.title("Hello"),
    ui.display(int.to_string(count)),
    ui.button("Count", on_click: bump),
  ], gap: ui.Xl, align: ui.Center, justify: ui.Middle) |> ui.fill()

// Light or dark, as the system is (and it follows when that changes).
effect fn main() -> Unit = ui.run(view)
```

The view is a function of the app's state. A click handler changes the
state, and Almide UI calls `view()` again and redraws. `ui.button` is one of
the [standard controls](ui.md#controls), styled by a theme that follows
the system's light or dark mode. The build adds what the web host calls
into, so the file is only the app. [Building UI](ui.md) covers views,
layout and input.

## Run it everywhere

```sh
almdui dev macos       # the desktop app, restarted on each save (or linux, windows)
almdui run ios         # the iOS simulator
almdui run android     # a running emulator or a connected device
almdui run web         # a release web build, served at localhost:8000
```

Builds go to `build/` in the app:

```sh
almdui build web       # build/web: a static site (any web host)
almdui build macos     # build/macos: the .app and the Mac App Store .pkg
almdui build ios       # build/ios: the Xcode archive (and .ipa when signed)
almdui build android   # build/android: the Play bundle (.aab) and an .apk
almdui build windows   # build/msix: the Microsoft Store package
almdui build linux     # build/flatpak: the Flathub bundle
```

The web build runs the app's wasm through `wasm-opt -Oz` (Binaryen,
downloaded once into the SDK's `.tools/`), which makes it about 28%
smaller; `almdui dev` skips that step so reloads stay quick.

A desktop OS builds its own platform; iOS and macOS need a Mac. CI runs
every platform's build, so a Mac is enough day to day: push, and
`.github/workflows/app.yml` builds the other platforms and uploads each
package as an artifact.

## Next

- [Building UI](ui.md)
- [`almide-ui.toml`](almide-ui-toml.md): the app's name, icon, version, assets
  and permissions.
- [Stores and signing](stores.md): from a build to a store listing.
