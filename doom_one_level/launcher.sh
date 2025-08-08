#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$HOME/.local/share/doom-one-level"
VENV_DIR="$APP_DIR/.venv"
PYTHON_BIN="python3"
PIP_BIN="${PYTHON_BIN} -m pip"

mkdir -p "$APP_DIR"

create_or_detect_env() {
  if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "Error: python3 is required" >&2
    return 2
  fi

  # Try to create venv if not present
  if [ ! -d "$VENV_DIR" ]; then
    set +e
    "$PYTHON_BIN" -m venv "$VENV_DIR"
    status=$?
    set -e
    if [ $status -ne 0 ]; then
      # Try virtualenv fallback
      set +e
      $PIP_BIN install --user --upgrade pip wheel setuptools >/dev/null 2>&1
      $PIP_BIN install --user virtualenv >/dev/null 2>&1
      status2=$?
      set -e
      if [ $status2 -eq 0 ]; then
        "$PYTHON_BIN" -m virtualenv "$VENV_DIR" || true
      fi
    fi
  fi

  # If venv exists but has no pip, try to bootstrap ensurepip; if that fails, use system
  if [ -x "$VENV_DIR/bin/python" ]; then
    set +e
    "$VENV_DIR/bin/python" -m pip --version >/dev/null 2>&1
    pip_ok=$?
    set -e
    if [ $pip_ok -ne 0 ]; then
      set +e
      "$VENV_DIR/bin/python" -m ensurepip --upgrade >/dev/null 2>&1
      "$VENV_DIR/bin/python" -m pip --version >/dev/null 2>&1
      pip_ok=$?
      set -e
    fi
    if [ $pip_ok -eq 0 ]; then
      echo "venv"
      return 0
    fi
  fi

  echo "system"
}

MODE=$(create_or_detect_env)

install_requirements() {
  if [ "$MODE" = "venv" ]; then
    "$VENV_DIR/bin/python" -m pip install --upgrade pip wheel setuptools
    "$VENV_DIR/bin/pip" install -r "$APP_DIR/requirements.txt"
  else
    $PIP_BIN install --user --upgrade pip wheel setuptools || true
    $PIP_BIN install --user -r "$APP_DIR/requirements.txt"
  fi
}

generate_icon() {
  if [ ! -f "$APP_DIR/icon.png" ]; then
    if [ -f "$APP_DIR/make_icon.py" ]; then
      if [ "$MODE" = "venv" ]; then
        "$VENV_DIR/bin/python" "$APP_DIR/make_icon.py" || true
      else
        "$PYTHON_BIN" "$APP_DIR/make_icon.py" || true
      fi
    fi
  fi
}

install_requirements || true
generate_icon || true

if [ "${SETUP_ONLY:-}" = "1" ]; then
  echo "Setup completed using $MODE Python environment."
  exit 0
fi

if [ "$MODE" = "venv" ]; then
  exec "$VENV_DIR/bin/python" "$APP_DIR/main.py"
else
  exec "$PYTHON_BIN" "$APP_DIR/main.py"
fi