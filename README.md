# A touch browser and WebKitGTK engine for old ARM tablets

A light web browser for 32-bit ARM tablets with 1 GB of RAM, plus the patches that make its engine fast enough for daily use on a 2012 Cortex-A9 with a Mali-400 GPU.

GTK 4 browsers and Firefox need OpenGL ES 3. On a Mali-400 they draw everything with the CPU: we measured **2 frames per second, against 17 here**.

## Features

- Tabs, bookmarks, searchable history, downloads, page zoom
- Advertising and tracking servers are never loaded, the biggest saving on a slow processor
- Hardware-decoded H.264 video
- Waits in memory, so it opens instantly

## The engine (WebKitGTK 2.54.5)

| File | Purpose |
|---|---|
| `engine/jit32.py` | Switches the JavaScript JIT back on for 32-bit ARM; upstream forces it off |
| `engine/direct_scanout.py`, `engine/webkit.patch` | Hands finished frames straight to the Wayland compositor instead of repainting a GTK 3 window |
| `engine/configure.sh`, `build.sh`, `toolchain.cmake` | Cross build with clang |
| `engine/test.js`, `test.sh`, `random_test.py` | Checks that the JIT and the interpreter give the same answers |
| `benchmarks/` | Scripts for measuring scrolling, start-up, video and frame rate |

## Install

1. Copy `browser.py` to `/usr/local/lib/aeon/tarayici.py` (the launcher expects this name) and `tarayici` to `/usr/local/bin/`. Needs Python 3, GTK 3 and WebKit2GTK 4.1.
2. Optional: unpack `aeon-webkit.tgz` from [Releases](https://github.com/Albumax/odys-aeon-browser/releases) into `/opt/aeon-webkit`. It is built for Debian 13 armhf.

Without the engine from step 2 the browser uses Debian's own WebKitGTK.

> **Security:** the custom engine does not update itself. Rebuild it when WebKitGTK publishes security fixes, or use Debian's engine with `MOTOR=eski tarayici`.

Engine source: Debian's `webkit2gtk 2.54.5-1~deb13u1` plus the patches here. The user interface is in Turkish.

---

Part of the [Odys Aeon project](https://github.com/Albumax/odys-aeon).

## License

MIT (engine patches: LGPL-2.1+ and BSD, like WebKit). Files with their own license header keep it. No warranty; use at your own risk.
