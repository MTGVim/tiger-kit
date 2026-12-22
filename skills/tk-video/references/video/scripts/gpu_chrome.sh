#!/bin/bash
# Run Chrome with the macOS GPU for WebGL renders: EXPLAINROO_CHROME=<this file> explainroo render ...
# Playwright's headless defaults select SwiftShader (CPU); drop those flags and select Metal.
if [ "$(uname -s)" != Darwin ]; then
  echo "gpu_chrome.sh: Metal needs macOS; use the default browser on this system" >&2
  exit 1
fi
args=()
for arg in "$@"; do
  case $arg in
    --use-angle=*|--use-gl=*|--enable-unsafe-swiftshader|--disable-gpu) ;;
    *) args+=("$arg") ;;
  esac
done
for chrome in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
              "/Applications/Chromium.app/Contents/MacOS/Chromium"; do
  [ -x "$chrome" ] && exec "$chrome" --use-angle=metal --enable-gpu "${args[@]}"
done
echo "gpu_chrome.sh: Google Chrome or Chromium is not in /Applications" >&2
exit 1
