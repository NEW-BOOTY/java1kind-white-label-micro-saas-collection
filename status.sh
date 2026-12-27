#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
DATA_DIR="${HOME}/.java1kind/wms"
if [ -f "$DATA_DIR/app.pid" ]; then
  PID=$(cat "$DATA_DIR/app.pid")
  if kill -0 "$PID" 2>/dev/null; then
    echo "RUNNING (PID $PID) — http://127.0.0.1:5012"
  else
    echo "STOPPED (stale PID file)"
    rm -f "$DATA_DIR/app.pid"
  fi
else
  echo "STOPPED"
fi
# Copyright © Devin B. Royal. All Rights Reserved.
