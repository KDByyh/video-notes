#!/usr/bin/env bash
# Resolve before changing directories. An explicit override must work.
choose_python() {
  local candidate resolved
  local candidates=(python3 python)
  if [[ -v PYTHON ]]; then candidates=("$PYTHON"); fi
  for candidate in "${candidates[@]}"; do
    if resolved=$("$candidate" -c 'import sys; sys.exit(2) if sys.version_info < (3,10) else print(sys.executable)' 2>/dev/null) && [[ -n "$resolved" ]]; then
      PY="$resolved"
      return 0
    fi
  done
  echo "需要 Python 3.10+，检查 PYTHON 和 PATH" >&2
  return 2
}
choose_python || exit 2
