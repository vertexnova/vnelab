---
name: vnelab-bench-safety
description: >
  Bench safety checklist for vnelab hardware work. Use before wiring, powering,
  uploading to, or measuring a circuit: power off to rewire, resistor on every
  LED, short check, motor supply, ground tie, and multimeter lead position.
---

# vnelab bench safety

Full text: `CODING_GUIDELINES.md` section 4. Run this list before power, and again when a circuit changes.

## Before you power

1. USB unplugged and any supply off while you rewire.
2. Every LED has a resistor in series, at least 150 ohm on a 5 V pin. Read the colour bands, confirm with the meter.
3. Meter on continuity across 5 V and GND: no beep. A beep is a short: find it first.
4. LED the right way round: long leg (anode, +) toward the pin, short leg (cathode, -) toward the resistor.
5. Nothing drives a motor from the Uno 5 V pin. Motors get the pack or the bench supply, and the grounds are tied.
6. Outputs that could move something are driven low in `setup()`.

## After you power

- Green ON LED steady. If it is off or flickering, unplug USB at once and look for a short.
- Nothing hot: a warm resistor or chip means stop and recheck.
- `arduino-cli board list` shows the Uno. No port usually means a charge-only cable, a loose plug, or a short.

## Measuring

- Voltage: red probe in V/ohm, meter on DC volts, across the part.
- Current: red probe in the mA jack, meter on mA, in series with the circuit. **Put the probe back in V/ohm afterwards.** A meter left on mA shorts the next thing you touch.
- Resistance: part out of the circuit, power off.
- Write the prediction first, then measure, then explain any gap.

## Limits to remember

- Uno pin: about 20 mA comfortable, 40 mA absolute. 5 V pin from USB: about 500 mA total, shared with everything.
- A red LED drops about 2 V, blue and white about 3 V. I = (5 V - Vf) / R.
- A stall or a short on a motor pulls far more than a running motor does.

## Stop rules

Stop and ask before: powering a circuit you have not checked for shorts, connecting a motor to a pin, using a supply above 5 V on the Uno, or changing a wire while powered.
