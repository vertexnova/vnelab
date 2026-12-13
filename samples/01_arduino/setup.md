# Arduino setup

Two tools talk to an Uno. The IDE is the windowed editor. The CLI is the same compiler and uploader from a terminal. A sketch written in one opens in the other, and the `.ino` file does not change. Pick the tool that matches the computer.

| Computer | IDE | CLI |
|---|---|---|
| Windows 10 or newer, 64-bit | Yes | Yes |
| macOS Intel or Apple Silicon | Yes | Yes |
| Linux x86-64 | Yes, AppImage | Yes |
| Linux ARM64, including the DGX Spark | No official build | Yes |

## IDE

Download from [arduino.cc/en/software](https://www.arduino.cc/en/software/). These steps follow IDE 2.3.

- **Windows**: run the `.exe` (the `.msi` is the same app for a managed install) and leave the USB driver option selected: that driver is how Windows sees the Uno.
- **macOS**: open the `.dmg` that matches the Mac (ARM64 for Apple Silicon) and drag **Arduino IDE** into **Applications**. The first launch may ask you to confirm the download in System Settings.
- **Linux x86-64**: download the 64-bit X86-64 AppImage, then:

```bash
sudo apt install libfuse2                     # Ubuntu 22.04 and newer, once
chmod +x arduino-ide_*_Linux_64bit.AppImage
./arduino-ide_*_Linux_64bit.AppImage
```

Then, on every system: open a sketch (the folder name and the `.ino` name must match), choose **Tools > Board > Arduino AVR Boards > Arduino Uno**, plug the Uno in with a data USB cable, and choose its port under **Tools > Port**. On Linux, also do [Linux port permission](#linux-port-permission).

To find the `vnelab` library with no flag, set **File > Preferences > Sketchbook location** to `samples/01_arduino`. Then, for task 06, open **Tools > Manage Libraries**, search for `LiquidCrystal I2C`, and install it: the IDE puts it in that sketchbook's `libraries` folder, beside `vnelab` (git ignores every library there but `vnelab`). The IDE already ships `Servo`.

## CLI

The CLI compiles and uploads. It has no editor: write the sketch in any editor. Official notes: [Arduino CLI installation](https://docs.arduino.cc/arduino-cli/installation/).

**macOS and Linux, x86-64 or ARM64**:

```bash
mkdir -p "$HOME/.local/bin"
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR="$HOME/.local/bin" sh
```

The script picks the build from `uname -m`; on the DGX Spark that prints `aarch64` and it installs `Linux_ARM64`. Homebrew (`brew install arduino-cli`) is the other official route on macOS and Linux.

**Windows**: take the Windows 64-bit zip or MSI from the installation page. Unzip into a folder on your `PATH`, or run the MSI. Git Bash can run the script above instead.

Open a new terminal. `arduino-cli version` should print a version.

### Uno support, once

```bash
arduino-cli core update-index
arduino-cli core install arduino:avr
arduino-cli board list
```

`board list` should show the Uno with the name `arduino:avr:uno`. Use a data cable: a charge-only cable powers the board and never creates a port.

### Libraries this track uses

| Library | Install | Used from |
|---|---|---|
| `vnelab` | none: pass `--library samples/01_arduino/libraries/vnelab`, or set the IDE sketchbook as above | 01 |
| `LiquidCrystal I2C` | `arduino-cli lib install "LiquidCrystal I2C"` | 06 |
| `Servo` | `arduino-cli lib install Servo` (the IDE ships it) | 07, 10 |

### Compile, upload, monitor

From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/01_button
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/01_button
arduino-cli monitor -p <port> -c baudrate=115200
```

The port is `/dev/cu.usbmodem1101` or similar on a Mac, `/dev/ttyACM0` on Linux and the Spark, `COM3` or similar on Windows. It can change with the USB socket: read it from `board list` before each upload. Close the monitor before the next upload: the monitor and the upload share the port.

## Linux port permission

The IDE and the CLI both fail with `Permission denied` when your user cannot open `/dev/ttyACM0`. The port belongs to group `dialout`:

```bash
sudo usermod -aG dialout $USER
```

Log out and back in, then unplug the USB cable and plug it in again. `groups` should include `dialout`.
