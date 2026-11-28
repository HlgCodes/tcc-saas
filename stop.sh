#!/usr/bin/env bash
# TCC SaaS - Detener backend y frontend (todo en local)
if [ -f /tmp/tcc-pids ]; then
  read -r BP FP < /tmp/tcc-pids
  [ -n "$BP" ] && kill "$BP" 2>/dev/null || true
  [ -n "$FP" ] && kill "$FP" 2>/dev/null || true
  rm -f /tmp/tcc-pids
fi
pkill -f "uvicorn app.main" 2>/dev/null || true
pkill -f "vite" 2>/dev/null || true
echo "Detenido."
