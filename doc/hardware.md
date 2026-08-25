# Hardware

## Elements used

The whole circuit runs inside the Wokwi simulator (`wokwi-project/diagram.json`),
but every part maps to a physical component.

| Element | Wokwi type | Role |
| ------- | ---------- | ---- |
| ESP32 DevKit-C v4 | `board-esp32-devkit-c-v4` | Microcontroller, Wi-Fi + MQTT client |
| Breadboard (half) | `wokwi-breadboard-half` | Wiring bus for rails and rows |
| DHT22 | `wokwi-dht22` | Temperature (°C) + relative humidity (%) sensor |
| Passive buzzer | `wokwi-buzzer` | Local alert sound (volume 0.5) |
| Red LED | `wokwi-led` | Local visual alert |
| 220 Ω resistor | `wokwi-resistor` (value 220) | LED current limiting |
| Servo motor | `wokwi-servo` | Actuador para control de ventilación/puerta |
| Serial monitor | `$serialMonitor` | ESP32 TX/RX debug output |

> The DHT22 pins are labeled `VCC`, `SDA` (data), `NC`, `GND` in the Wokwi
> part. `SDA` here is the DHT22 **data line**, not I²C.

## Pin mapping

| ESP32 pin | Destination            | Notes |
| --------- | ---------------------- | ----- |
| `5V`      | Breadboard `bp.1`      | Power rail (red) |
| `GND.1`   | Breadboard `bn.1`      | Ground rail (black) |
| GPIO 13   | DHT22 `SDA` (data)     | One-wire data line |
| GPIO 26   | Buzzer `+`             | Alert sound control |
| GPIO 27   | LED anode (via 220 Ω)  | Visual alert control |
| GPIO 33   | Servo `PWM`            | Control de posición del servo |
| `TX` / `RX` | Serial monitor     | Debug output at 115200 baud |
| `3.3V` / `5V` | DHT22 `VCC`      | Powered from the 5 V rail |

The ESP32 DevKit-C v4 board used by the firmware is `az-delivery-devkit-v4`,
a board with an ESP32-WROOM-32 module.

## Circuit description

**Power distribution**
`esp:5V` feeds the breadboard power rail (`bp`) and `esp:GND.1` feeds the ground
rail (`bn`). Jumpers from the rails power the rows used by the DHT22.

**DHT22 (temperature + humidity)**
- VCC → row `3b` (5 V rail via `bb3:bp.2 → 3b.j`).
- GND → row `6b` (ground rail via `bb3:bn.5 → 6b.j`).
- Data → row `4b`, wired to GPIO 13 (`esp:13`).

**Red LED alert (GPIO 27)**
- GPIO 27 (`esp:27`) → row `15t` → resistor `r1` (220 Ω) → row `21t` → LED anode.
- LED cathode (row `22t`) → ground rail.

```text
GPIO 27 ─── 220 Ω ─── LED(+) ─── LED(−) ─── GND
```

**Buzzer (GPIO 26)**
- GPIO 26 (`esp:26`) → row `27b` → buzzer `+`.
- Buzzer `−` (row `28b`) → ground rail.

**Servo motor (GPIO 33)**
- GPIO 33 (`esp:33`) → servo `PWM` (señal de control).
- Servo `V+` → power rail (5 V via `bb3:bp.8`).
- Servo `GND` → ground rail (`bb3:bn.9`).

## Notes

- The LED is driven **active-high**: `digitalWrite(LED_PIN, HIGH)` lights it.
- A pull-up/pull-down is not required for the DHT22 in this circuit; the
  sensor handles the one-wire signalling itself.
- The circuit draws current well within a USB-supplied 5 V rail, so no extra
  regulation is needed in simulation or with a real board + DHT22 module.
- Only the DHT22 data line, the buzzer and the LED are connected to firmware
  pins — everything else is power.

See `wokwi-project/diagram.json` for the full wiring definition.