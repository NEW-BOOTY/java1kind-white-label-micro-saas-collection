#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
DATA_DIR="${HOME}/.java1kind/wms"
if [ -f "$DATA_DIR/app.pid" ]; then
  PID=$(cat "$DATA_DIR/app.pid")
  kill "$PID" 2>/dev/null && echo "Stopped (PID $PID)." || echo "Process not running."
  rm -f "$DATA_DIR/app.pid"
else
  echo "No PID file found."
fi
# Copyright © Devin B. Royal. All Rights Reserved.
