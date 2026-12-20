#!/usr/bin/env bash
# Fetch the authors' model (with its v630 connectome) and flylite at pinned commits into vendor/ (git-ignored, ~380 MB).
# Only needed to rebuild third_party/ with scripts/make_third_party.py; runs use third_party/. Needs access to GitHub.
set -euo pipefail
cd "$(dirname "$0")/.."
get() { # url commit dir
  if [ "$(git -C "vendor/$3" rev-parse HEAD 2>/dev/null || true)" = "$2" ]; then echo "ok: $3"; return; fi
  if [ -e "vendor/$3" ]; then echo "vendor/$3 exists at another commit; move it away first" >&2; exit 1; fi
  git init -q "vendor/$3"
  git -C "vendor/$3" fetch -q --depth 1 "$1" "$2"
  git -C "vendor/$3" checkout -q FETCH_HEAD
}
mkdir -p vendor
get https://github.com/philshiu/Drosophila_brain_model.git 91bdd1e7dcf193f3e7ca5a8933497fcef63b7960 Drosophila_brain_model
get https://github.com/aikian/flylite.git cba2afaa7b722936c7682d68e2dd1c5b05e24aa5 flylite
if command -v sha256sum >/dev/null; then sha256sum -c config/vendor.sha256; else shasum -a 256 -c config/vendor.sha256; fi
