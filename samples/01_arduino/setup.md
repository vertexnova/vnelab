# Arduino setup

Two tools talk to an Uno. The IDE is the windowed editor. The CLI is the same compiler and uploader from a terminal. A sketch written in one opens in the other. Pick the tool that matches the computer.

Downloads for the IDE are on [arduino.cc/en/software](https://www.arduino.cc/en/software/). The IDE version these steps follow is 2.3. It needs Windows 10 or newer (64-bit), macOS 10.15 Catalina or newer, or 64-bit Linux on an Intel or AMD processor.

| Computer | IDE | CLI |
|---|---|---|
| Windows 10 or newer, 64-bit | Yes | Yes |
| macOS Intel | Yes | Yes |
| macOS Apple Silicon | Yes | Yes |
| Linux x86-64 | Yes, AppImage | Yes |
| Linux ARM64, including this DGX Spark | No official build | Yes |

## IDE on Windows

1. On the software page, download the Windows `.exe`. The `.msi` is the same app for a managed install. The zip is a portable copy.
2. Run the file and accept the installer prompts. Leave the USB driver option selected. That driver is how Windows sees the Uno.
3. Start Arduino IDE from the Start menu.
4. Open a sketch. The folder name and the `.ino` file name must match.
5. Choose **Tools > Board > Arduino AVR Boards > Arduino Uno**.
6. Plug the Uno in with a data USB cable. Choose **Tools > Port** and pick the new COM port.

## IDE on macOS

1. Download the macOS disk image that matches the Mac. Apple Silicon uses the ARM64 `.dmg`. An Intel Mac uses the other 64-bit `.dmg`.
2. Open the disk image and drag **Arduino IDE** into **Applications**.
3. Open it from Applications. The first launch may ask you to confirm the download in System Settings.
4. Choose **Tools > Board > Arduino Uno**, plug the board in, and choose its port under **Tools > Port**.

## IDE on Linux x86-64

1. Download the Linux AppImage labeled 64-bit X86-64. There is no AppImage for ARM64.
2. Make it executable and start it:

```bash
chmod +x arduino-ide_*_Linux_64bit.AppImage
./arduino-ide_*_Linux_64bit.AppImage
```

Ubuntu 22.04 and newer need FUSE 2 before that AppImage will start:

```bash
sudo apt install libfuse2
```

3. In the IDE, choose **Tools > Board > Arduino Uno** and the port `/dev/ttyACM0` or `/dev/ttyUSB0`.
4. Give your user permission to open that port. The section **Linux port permission** below is the same for the IDE and the CLI.

## CLI, the setup without the IDE

The CLI compiles and uploads. It has no editor. Write the sketch in any editor. Official install notes are at [Arduino CLI installation](https://docs.arduino.cc/arduino-cli/installation/).

### macOS and Linux x86-64

This puts `arduino-cli` on your `PATH`:

```bash
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR="$HOME/.local/bin" sh
```

Open a new terminal. `arduino-cli version` should print a version.

Homebrew on macOS or Linux is the other official route:

```bash
brew install arduino-cli
```

### Windows

Windows does not include `sh`, so use the download instead of the script. On the [CLI installation page](https://docs.arduino.cc/arduino-cli/installation/), take the Windows 64-bit zip or the 64-bit MSI. Unzip the zip into a folder that is on your `PATH`, or run the MSI. Then open a new Command Prompt or PowerShell and run `arduino-cli version`.

Git Bash on Windows can run the same install script as macOS and Linux.

### CLI on the DGX Spark

The Spark is Linux ARM64. The windowed IDE does not install. Use the CLI.

1. Confirm the processor:

```bash
uname -m
```

The line should be `aarch64`.

2. Install the ARM64 CLI into your home directory:

```bash
mkdir -p "$HOME/.local/bin"
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR="$HOME/.local/bin" sh
```

The installer picks `Linux_ARM64` from `uname -m`. `$HOME/.local/bin` is already on the `PATH` for this account. Open a new terminal if `arduino-cli` is not found.

3. Check the install:

```bash
arduino-cli version
```

4. Install Uno support and look for the board:

```bash
arduino-cli core update-index
arduino-cli core install arduino:avr
arduino-cli board list
```

5. Allow uploads. The Uno port is group `dialout`:

```bash
sudo usermod -aG dialout $USER
```

Log out and back in, then unplug the USB cable and plug it in again. `groups` should include `dialout`.

6. `arduino-cli board list` should then show the Uno on `/dev/ttyACM0` with the name `arduino:avr:uno`. Use a data cable. A charge-only cable powers the board and never creates a port.

### Uno support, on every operating system

The CLI does not know about the Uno until the AVR core is installed:

```bash
arduino-cli core update-index
arduino-cli core install arduino:avr
arduino-cli board list
```

`board list` should show the Uno. The board name to pass later is `arduino:avr:uno`. On the Spark that port is `/dev/ttyACM0`.

### Compile and upload

From the repo root, after the sketch folder exists:

```bash
arduino-cli compile --fqbn arduino:avr:uno samples/01_arduino/00_blink
arduino-cli upload -p /dev/ttyACM0 --fqbn arduino:avr:uno samples/01_arduino/00_blink
```

On a Mac the port looks like `/dev/cu.usbmodem1101`, and on Windows like `COM3`, instead of `/dev/ttyACM0`. Read the name from `arduino-cli board list`.

The serial monitor is:

```bash
arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200
```

Close the monitor before the next upload. The monitor and the upload share the port.

The LCD library used from task 06 is:

```bash
arduino-cli lib install "LiquidCrystal I2C"
```

## Linux port permission

The IDE and the CLI both fail with `Permission denied` when your user cannot open `/dev/ttyACM0`. On the Spark that port is group `dialout`.

```bash
sudo usermod -aG dialout $USER
```

Log out and back in. Unplug the USB cable and plug it in again. `groups` should then include `dialout`.

Use a cable that carries data. A charge-only cable powers the Uno and never creates a port.

## What to use where

Write sketches on a Windows PC, a Mac, or a Linux x86-64 PC in the IDE if you want the window. On this DGX Spark, use the CLI. Copy the sketch folder either way. The `.ino` file does not change.
