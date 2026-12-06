# Multimeter

A one-page guide to a three-jack digital multimeter with a rotary dial, like the Plusivo on the bench. It is written for that class of meter, not for one model: check the labels on your own meter, and where this page and the printed dial disagree, the dial wins.

## Jacks and leads

| Jack | Use | Lead |
|---|---|---|
| `COM` | Common. Always the black lead. | black |
| `V ohm mA` (sometimes `VOmA`) | Volts, ohms, continuity, diode, and small currents (up to about 200 mA). | red |
| `10A` | Large currents only, with the circuit's full current going through the meter. | red |

Every sample in `01_arduino` uses `COM` and `V ohm mA`. Do not use the `10A` jack: it has no way to limit the current, and a Uno circuit never needs it.

## Dial sections

| Section | Marked | Measures | Leads go |
|---|---|---|---|
| DC volts | `V` with a straight line, or `DCV` | A voltage between two points, such as a rail against `GND` | across the part (in parallel) |
| AC volts | `V` with a wave, or `ACV` | Mains and transformers. Not used in this repo. | |
| Ohms | the omega sign | Resistance of a part that is not powered | across the part, power off |
| Continuity | a sound-wave or speaker symbol, often shared with the diode position | A beep when two points are joined (under about 50 ohm) | across the two points, power off |
| DC current | `A` or `mA` with a straight line | Current through the circuit | in series: the meter becomes part of the wire |

## Ranges

Numbers on the dial (200, 2k, 20k, 200k, 2M for ohms) are the largest value that range can show. Pick the smallest range that is above your expected value: a 10k pot reads on the 20k range. A display that shows `1` on the left, or `OL`, means over range: turn the dial up one step. An auto-ranging meter has one position per quantity and picks the range itself.

## Three habits

1. **Power off to measure resistance.** Ohms and continuity are measured by the meter's own small current. A powered circuit gives wrong readings and can damage the meter. Unplug the USB cable first.
2. **Move the red lead back to `V ohm mA` after any current measurement.** A meter left on a current range is a near-short across whatever you touch next. Set the dial back to DC volts as well.
3. **Predict, then measure.** Write the number down before you read it. The gap is the lesson.

## Checks used in the samples

| Check | Dial | Expect |
|---|---|---|
| No short before power | Continuity, across the `5V` rail and the `GND` rail | No beep |
| A supply rail | DC volts (20 V), black on `GND`, red on the rail | About 5 V on `5V`, about 3.3 V on `3V3`. An Uno on USB is often 4.7 to 5.0 V |
| A resistor | Ohms, 20k range for a 10k resistor | The marked value, within the gold band (5 percent) |
| A button | Continuity, across the two wired pins | Beeps only while pressed |
| A potentiometer | Ohms, 20k range, pot out of the circuit | See [03_analog_pot](../samples/01_arduino/03_analog_pot/README.md#meet-the-potentiometer) |

## Limits

- Cheap meters are accurate to about 0.5 to 1 percent of the reading plus a few counts. That is plenty for these samples and not enough to calibrate a sensor to a tenth of a degree.
- Probe tips and your fingers add resistance: pinching both probes while reading 10k changes the reading by your skin. Hold one probe only, or use clips.
- Continuity beeps below a threshold that differs by meter. A beep means joined, a silence means not joined at the threshold, and nothing more.
