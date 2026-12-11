#!/usr/bin/env bash
set -euo pipefail
index=https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli version
arduino-cli config init --overwrite
arduino-cli core update-index --additional-urls "$index"
arduino-cli core install esp32:esp32@3.2.1 --additional-urls "$index"
arduino-cli lib install --no-deps "Adafruit BusIO@1.17.4" "Adafruit GFX Library@2.0.0" "Adafruit ST7735 and ST7789 Library@1.12.0" "Adafruit seesaw Library@1.7.10" "SD@1.3.0" "U8g2_for_Adafruit_GFX@1.8.0" "OneWire@2.3.8" "DallasTemperature@4.0.6" "PubSubClient@2.8.0"
arduino-cli core list
arduino-cli lib list
