# Getting started: platformio + wokwi in VS Code

This guide sets up a local environment to build and simulate the ESP32 firmware
of this project. No physical hardware is required: the Wokwi extension runs the
simulation inside VS Code using the firmware binary compiled by PlatformIO.

## 1. Install Visual Studio Code

Download from <https://code.visualstudio.com/download> and run the installer
(defaults are fine). VS Code works on Windows, macOS and Linux.

## 2. Install the PlatformIO extension

1. Open VS Code and go to the **Extensions** view (`Ctrl+Shift+X` on
   Windows/Linux, `Cmd+Shift+X` on macOS).
2. Search for **PlatformIO IDE** (publisher *PlatformIO*, ID
   `platformio.platformio-ide`).
3. Click **Install** and wait for the PlatformIO Core to initialize (it shows a
   progress bar on the bottom right on first load).

PlatformIO gives us the toolchain for the ESP32 + the **Build** task. The
project already contains the recommended extension in
`.vscode/extensions.json`.

## 3. Install the Wokwi Simulator extension

1. In the same **Extensions** view search for **Wokwi Simulator** (publisher
   *Wokwi*, ID `Wokwi.wokwi-vscode`), or install directly from the
   [Marketplace](https://marketplace.visualstudio.com/items?itemName=Wokwi.wokwi-vscode).
2. Click **Install** and allow the extension to download the Wokwi CLI.

### Request a Wokwi license

The VS Code simulator requires a license (free for personal use, valid
**30 days**, renewable):

1. Open the command palette with `F1`.
2. Type and select **Wokwi: Request a new license**.
3. Accept opening the external Wokwi website, then click **GET YOUR LICENSE**.
4. The browser redirects back to VS Code to activate the license.

Renew exactly the same way after 30 days. One license is tied to the GitHub or
Google account used on wokwi.com.

## 4. Open the project

- `File` → `Open Folder…` and select the **`wokwi-project`** folder of this
  repository.
- The Wokwi and PlatformIO views should appear in the activity bar.

> Tip: when VS Code asks whether you trust the workspace, choose **Yes, I trust
> the authors** so the extensions work fully.

### Create the secrets header

The firmware reads its connection settings from `include/secrets.h`, which is
git-ignored and not part of the repository. Before the first build, copy the
template and fill in the real broker credentials:

```sh
cp include/secrets.h.example include/secrets.h
```

Then open `include/secrets.h` and replace `your-broker.emqxcloud.com`,
`your-username`, `your-password` and the CA certificate with the real values.
Without this file the build fails (`secrets.h: No such file`). Never share or
commit `include/secrets.h` — see [`doc/security.md`](../../doc/security.md).

## 5. Build the firmware

- `F1` → **PlatformIO: Build**, or press the **✓** button at the bottom status
  bar.
- On success the artifacts land in
  `.pio/build/az-delivery-devkit-v4/firmware.bin` and `firmware.elf`.
- `wokwi.toml` already points the simulator at those paths.

## 6. Start the simulation

- Open **`diagram.json`** — it renders as the circuit editor — and press the
  green **▶** (Run) button, or
- `F1` → **Wokwi: Start Simulator**.

What you should see:

- A **Serial Monitor** tab with the firmware logs (`Connecting WiFi …`,
  `Connected`, and temperature/humidity/alert lines every 5 s).
- The DHT22 returning readings.
- LED + buzzer activating when you move the sensor sliders above
  `37 °C` / `70 %` in the diagram.

## Using the browser simulator (optional)

- Everything also runs at <https://wokwi.com>. Create a new ESP32 project and
  paste `diagram.json` + `src/main.cpp`, or drag the files into the editor.
- The VS Code flow is preferred here because it compiles locally with PlatformIO
  and keeps the files in sync with the repo.

## Troubleshooting

| Symptom | Likely cause / fix |
| ------- | ------------------ |
| Beacon/download of the Wokwi CLI fails | Corporate firewall or proxy. Retry; check the extension output log. |
| "License expired" when running | Request a new license (`F1` → *Wokwi: Request a new license*). |
| "Cannot find `firmware.bin`" | Build first with PlatformIO (step 5) so `wokwi.toml` paths exist. |
| Serial monitor empty | Open an editor and press **▶** to restart; confirm baud 115200. |
| Simulation runs but no MQTT connection | The broker is remote (EMQX Cloud). Verify the endpoint is reachable and the deployment is running (it pauses after 5 days of no connections). |
| Wokwi and PlatformIO collide on shortcuts | Rebuild once; the extensions coexist. Restart VS Code if the status bar shows no buttons. |
| `diagram.json` opens as text | Right-click → **Open With…** → *Wokwi* (or let Wokwi be the default). |

## Links

- Wokwi: <https://wokwi.com> — simulator + projects gallery
- Wokwi docs: <https://docs.wokwi.com>
- Wokwi VS Code extension: <https://marketplace.visualstudio.com/items?itemName=Wokwi.wokwi-vscode>
- PlatformIO docs: <https://docs.platformio.org>
- This project's README: [`../README.md`](../README.md)