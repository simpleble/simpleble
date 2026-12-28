#!/usr/bin/env bash
set -euo pipefail

PREFIX="${1:-/tmp/install}"
MODE="${2:-build}"
WORK_DIR="${DBUS_BUILD_WORKDIR:-/tmp/simpleble-dbus-build}"
EXPAT_PREFIX="$WORK_DIR/expat-install"
JOBS="${CMAKE_BUILD_PARALLEL_LEVEL:-4}"

# Pin libexpat 2.7.0 and dbus 1.16.2.
EXPAT_HASH=6d4ffe856df497ac2cae33537665c3fec7ec8a00
DBUS_HASH=958bf9db2100553bcd2fe2a854e1ebb42e886054

verify_install() {
  if [[ ! -f "$PREFIX/lib/libdbus-1.so.3" || ! -f "$PREFIX/lib/pkgconfig/dbus-1.pc" || ! -f "$PREFIX/lib/cmake/DBus1/DBus1Config.cmake" ]]; then
    echo "ERROR: incomplete minimal libdbus-1 installation at $PREFIX" >&2
    return 1
  fi

  local dbus_so needed lib dbus_strings
  dbus_so="$(readlink -f "$PREFIX/lib/libdbus-1.so.3")"
  if [[ ! -f "$dbus_so" ]]; then
    echo "ERROR: libdbus-1.so.3 target missing under $PREFIX/lib" >&2
    return 1
  fi

  needed="$(readelf -d "$dbus_so" | awk -F'[][]' '/\(NEEDED\)/{print $2}')"
  echo "libdbus-1 DT_NEEDED:"
  echo "$needed"
  while IFS= read -r lib; do
    case "$lib" in
      libpthread.so.*|librt.so.*|libc.so.*|ld-linux*.so.*|libdl.so.*) ;;
      "") ;;
      *)
        echo "ERROR: unexpected DT_NEEDED library in $dbus_so: $lib" >&2
        return 1
        ;;
    esac
  done <<< "$needed"

  dbus_strings="$(strings "$dbus_so")"
  if ! grep -Fxq "unix:path=/run/dbus/system_bus_socket" <<< "$dbus_strings"; then
    echo "ERROR: $dbus_so is missing default system bus address unix:path=/run/dbus/system_bus_socket" >&2
    return 1
  fi
  if grep -Fq "$PREFIX" <<< "$dbus_strings"; then
    echo "ERROR: $dbus_so embeds build prefix $PREFIX" >&2
    return 1
  fi
  if compgen -G "$PREFIX/lib/libexpat*" > /dev/null; then
    echo "ERROR: $PREFIX/lib unexpectedly contains libexpat artifacts" >&2
    return 1
  fi
}

ensure_checkout() {
  local url="$1"
  local dir="$2"
  local expected_hash="$3"
  if [[ ! -d "$dir/.git" ]]; then
    rm -rf "$dir"
    git clone --no-checkout "$url" "$dir"
  fi
  local current_hash=""
  current_hash="$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)"
  if [[ "$current_hash" != "$expected_hash" ]]; then
    git -C "$dir" checkout --force "$expected_hash"
  fi
}

if [[ "$MODE" == "--verify-only" ]]; then
  verify_install
  exit 0
fi

if [[ "$MODE" != "build" ]]; then
  echo "Usage: $0 [prefix] [--verify-only]" >&2
  exit 2
fi

if [[ -f "$PREFIX/lib/libdbus-1.so.3" && -f "$PREFIX/lib/pkgconfig/dbus-1.pc" && -f "$PREFIX/lib/cmake/DBus1/DBus1Config.cmake" ]]; then
  echo "Minimal libdbus-1 already present at $PREFIX; verifying..."
  verify_install
  exit 0
fi

mkdir -p "$WORK_DIR" "$EXPAT_PREFIX" "$PREFIX"

# Build libexpat into a staging prefix so libexpat.so.1 does not end up in
# $PREFIX/lib and cannot shadow the container's system libexpat when callers
# prepend $PREFIX/lib to LD_LIBRARY_PATH.
EXPAT_DIR="$WORK_DIR/expat"
ensure_checkout https://github.com/libexpat/libexpat.git "$EXPAT_DIR" "$EXPAT_HASH"
cmake -S "$EXPAT_DIR/expat" -B "$EXPAT_DIR/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$EXPAT_PREFIX" \
  -DCMAKE_INSTALL_LIBDIR=lib \
  -DEXPAT_BUILD_DOCS=OFF \
  -DEXPAT_BUILD_EXAMPLES=OFF \
  -DEXPAT_BUILD_TESTS=OFF \
  -DEXPAT_BUILD_TOOLS=OFF
cmake --build "$EXPAT_DIR/build" --config Release --parallel "$JOBS"
cmake --install "$EXPAT_DIR/build" --prefix "$EXPAT_PREFIX"

# Build dbus 1.16.2 with systemd, GLib, and X11 explicitly disabled so
# libdbus-1 depends only on libc/libpthread/librt, and point the default system
# bus socket and machine-id at the standard runtime paths instead of $PREFIX.
DBUS_DIR="$WORK_DIR/dbus"
ensure_checkout https://gitlab.freedesktop.org/dbus/dbus.git "$DBUS_DIR" "$DBUS_HASH"
cmake -S "$DBUS_DIR" -B "$DBUS_DIR/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$PREFIX" \
  -DCMAKE_INSTALL_LIBDIR=lib \
  -DCMAKE_INSTALL_LOCALSTATEDIR=/var \
  -DCMAKE_INSTALL_RUNSTATEDIR=/run \
  -DCMAKE_PREFIX_PATH="$EXPAT_PREFIX;$PREFIX" \
  -DEXPAT_ROOT="$EXPAT_PREFIX" \
  -DDBUS_SESSION_SOCKET_DIR=/tmp \
  -DDBUS_SYSTEM_BUS_DEFAULT_ADDRESS=unix:path=/run/dbus/system_bus_socket \
  -DDBUS_BUILD_TESTS=OFF \
  -DDBUS_DISABLE_ASSERT=ON \
  -DDBUS_WITH_GLIB=OFF \
  -DDBUS_BUILD_X11=OFF \
  -DENABLE_SYSTEMD=OFF
cmake --build "$DBUS_DIR/build" --config Release --parallel "$JOBS"
cmake --install "$DBUS_DIR/build" --prefix "$PREFIX"

verify_install
