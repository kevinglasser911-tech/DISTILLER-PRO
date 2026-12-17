#!/usr/bin/env bash
set -euo pipefail
out="${1:-build}"
mkdir -p "$out"
out="$(realpath "$out")"
version="$(python3 - <<'PY'
import re
from pathlib import Path
m = re.search(r'^#define DISTILLER_FIRMWARE_VERSION "V([0-9]+\.[0-9]+\.[0-9]+)-C3"$', Path('DISTILLER_Pro/DISTILLER_Pro.ino').read_text(), re.M)
assert m, 'Stable firmware version required'
print(m.group(1))
PY
)"
if [[ "${GITHUB_REF:-}" == refs/tags/* ]]; then
  [[ "${GITHUB_REF_NAME#V}" == "$version" || "${GITHUB_REF_NAME#v}" == "$version" ]]
fi
python3 DISTILLER_Pro/tools/build_web.py
python3 DISTILLER_Pro/tools/check_web_versions.py
python3 - "$version" <<'PY'
import re, json, sys
from pathlib import Path
root = Path('DISTILLER_Pro')
h = (root/'distiller_pro_web_page.h').read_text()
m = re.search(r'DISTILLER_WEB_BUILD_INFO\[\] PROGMEM =\s*(".*?");', h, re.S)
assert m and json.loads(json.loads(m.group(1)))['version'] == 'V'+sys.argv[1], 'WEB and firmware version mismatch'
PY
for test in test_controller_health.py test_browser_ota131.py test_browser_flow131.py test_tft_font130.py test_ota_guard.py test_release_catalog.py test_v119_eeprom.py test_v119_storage.py test_wifi_trial.py test_wifi_storage124.py test_ha_payload.py test_telegram_bot114.py test_tg_time128.py test_menu134.py test_clock136.py; do
  python3 "DISTILLER_Pro/tools/$test"
done
arduino-cli compile --fqbn esp32:esp32:esp32c3:FlashSize=4M,PartitionScheme=min_spiffs,CDCOnBoot=cdc --output-dir "$out" DISTILLER_Pro
python3 .github/scripts/web_factory.py verify "$out/DISTILLER_Pro.ino.merged.bin" --tag "V$version" --app "$out/DISTILLER_Pro.ino.bin" --output "$out/DISTILLER_Pro.factory.bin"
(
  cd "$out"
  sha256sum DISTILLER_Pro.ino.bin DISTILLER_Pro.factory.bin > SHA256SUMS.txt
)
{
  printf 'Version: V%s-C3\n' "$version"
  printf 'Commit: %s\n' "$(git rev-parse HEAD)"
  printf 'FQBN: esp32:esp32:esp32c3:FlashSize=4M,PartitionScheme=min_spiffs,CDCOnBoot=cdc\n'
  arduino-cli version
  arduino-cli core list
  arduino-cli lib list
} > "$out/BUILD-INFO.txt"
