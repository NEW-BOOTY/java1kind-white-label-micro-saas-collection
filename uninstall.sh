#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
DATA_DIR="${HOME}/.java1kind/wms"
read -r -p "Remove all White-Label Micro-SaaS Collection data and virtual environment? [y/N] " confirm
if [[ "$confirm" =~ ^[Yy]$ ]]; then
  ./stop.sh 2>/dev/null || true
  rm -rf "$DATA_DIR"
  echo "White-Label Micro-SaaS Collection uninstalled."
fi
# Copyright © Devin B. Royal. All Rights Reserved.
