#!/bin/bash
# CJK fallback for headless card rendering. The page still loads the vendored
# Noto Serif TC woff2 first; this only fills glyphs the subset does not carry.
set -euo pipefail

if ! fc-list : family | grep -q "Noto Serif CJK TC"; then
  sudo apt-get update
  sudo apt-get install -y fonts-noto-cjk
fi

sudo tee /etc/fonts/conf.d/99-daily-texts-cjk.conf >/dev/null <<'EOF'
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <alias>
    <family>Songti TC</family>
    <prefer><family>Noto Serif CJK TC</family></prefer>
  </alias>
</fontconfig>
EOF
fc-cache -f >/dev/null
