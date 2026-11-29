#!/usr/bin/env python3
"""
mic_calibrate.py - Works out the map() bounds for the 8x8 audio visualiser.

The visualiser turns the mic's peak to peak spread into a column height with
map(peakToPeak, 0, 300, 0, 8), and that 300 is marked "TWEAK THIS" because it
depends on the microphone module, its gain trimmer, the supply rail and how
far away the sound is. This reads the mic-level-serial stream, takes the same
50 ms peak to peak windows on the host and prints the bounds to paste back.

    ./mic_calibrate.py --port /dev/cu.usbmodem1101          live, with meter
    ./mic_calibrate.py --port /dev/cu.usbmodem1101 --record quiet.csv
    ./mic_calibrate.py --replay quiet.csv                   analyse a capture

Live capture needs pyserial. Replay does not, and neither does anything a
test touches.

mic-level-serial waits 10 ms between readings, so the stream carries about
100 a second. That gives only five or so readings per 50 ms window against the
hundreds the board takes, so the suggested ceiling comes out a little low. The
real period is measured from the timestamps whenever a capture has them.

It has these parts:
 - parse_line() and parse_capture() read a saved capture
 - measure_sample_period() works out the real time between readings
 - peak_to_peak_windows() reduces the readings to one spread per window
 - median() and percentile() are the statistics behind the bounds
 - recommend() picks the floor and ceiling
 - level_for() and bar() turn a spread into a column height or a meter
 - read_serial() captures from the board
 - report() and histogram() print the result
 - main() is the command line wrapper

Author: Rupert
"""

import argparse
import collections
import sys
import time

# Matches the sampling window in audio-visualiser-8x8.ino.
WINDOW_MS = 50.0

# Rows on the matrix, so the top of the range maps to a full column.
MATRIX_ROWS = 8

# The Uno ADC is 10 bit, so peak to peak cannot exceed this.
ADC_MAX = 1023


Sample = collections.namedtuple("Sample", "t_ms value")


# Rupert - Created function, turns one capture line into a Sample, or None if it is not a reading
def parse_line(line, index, sample_period_ms):
    line = line.strip()
    if not line:
        return None

    if "," in line:
        t_text, _, v_text = line.partition(",")
        try:
            return Sample(float(t_text), int(v_text))
        except ValueError:
            return None

    # a bare value from the serial monitor gets its time from the assumed period
    try:
        return Sample(index * sample_period_ms, int(line))
    except ValueError:
        return None


# Rupert - Created function, parses every line of a capture and skips anything unreadable
def parse_capture(lines, sample_period_ms=10.0):
    samples = []
    for line in lines:
        sample = parse_line(line, len(samples), sample_period_ms)
        if sample is not None:
            samples.append(sample)
    return samples


# Rupert - Created function, median gap between readings in ms, or None with fewer than two
def measure_sample_period(samples):
    if len(samples) < 2:
        return None
    gaps = sorted(b.t_ms - a.t_ms for a, b in zip(samples, samples[1:]))
    return median(gaps)


# Rupert - Created function, one peak to peak spread per window, like the sketch's sampling loop
def peak_to_peak_windows(samples, window_ms=WINDOW_MS):
    if not samples:
        return []

    windows = []
    window_start = samples[0].t_ms
    lo = hi = samples[0].value

    for sample in samples[1:]:
        if sample.t_ms - window_start >= window_ms:
            windows.append(hi - lo)
            window_start = sample.t_ms
            lo = hi = sample.value
        else:
            lo = min(lo, sample.value)
            hi = max(hi, sample.value)

    windows.append(hi - lo)
    return windows


# Rupert - Created function, median of a list of numbers
def median(values):
    if not values:
        raise ValueError("median of no values")
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2.0


# Rupert - Created function, linearly interpolated percentile with pct from 0 to 100
def percentile(values, pct):
    if not values:
        raise ValueError("percentile of no values")
    if not 0 <= pct <= 100:
        raise ValueError("percentile out of range: %r" % pct)

    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])

    pos = (len(ordered) - 1) * (pct / 100.0)
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    weight = pos - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


# Rupert - Created function, suggests map() bounds from the spread of the windows
def recommend(windows):
    if not windows:
        raise ValueError("no windows to analyse")

    # the 5th percentile is the room and the module's own noise, so mapping
    # from it rather than 0 lets the display go dark when it is quiet
    floor = percentile(windows, 5)
    # the 95th rather than the max, so one loud spike does not set the scale.
    # constrain() in the sketch clips the few windows above it
    ceiling = percentile(windows, 95)

    # Keep the range usable even if the capture is nearly silent throughout.
    if ceiling - floor < 1.0:
        ceiling = floor + 1.0

    return {
        "count": len(windows),
        "min": min(windows),
        "max": max(windows),
        "median": median(windows),
        "floor": int(round(floor)),
        "ceiling": int(round(ceiling)),
        "clipped_pct": 100.0 * sum(1 for w in windows if w > ceiling) / len(windows),
        "dark_pct": 100.0 * sum(1 for w in windows if w <= floor) / len(windows),
    }


# Rupert - Created function, the column height the sketch would show with these bounds
def level_for(pp, floor, ceiling, rows=MATRIX_ROWS):
    if ceiling <= floor:
        raise ValueError("ceiling must be above floor")
    scaled = (pp - floor) * rows // (ceiling - floor)
    return int(max(0, min(rows, scaled)))


# Rupert - Created function, a one line meter for the live display
def bar(pp, ceiling, width=40):
    if ceiling <= 0:
        return ""
    filled = int(min(1.0, pp / float(ceiling)) * width)
    return "#" * filled + "-" * (width - filled)


# Rupert - Created function, streams from the board with a live meter until the time is up
def read_serial(port, baud, seconds, record=None, quiet=False):
    try:
        import serial  # pyserial, only needed for live capture
    except ImportError:
        sys.exit("Live capture needs pyserial:\n\n    pip install pyserial\n\n"
                 "Or analyse a saved capture with --replay.")

    samples = []
    sink = open(record, "w") if record else None

    try:
        with serial.Serial(port, baud, timeout=1) as link:
            # The Uno resets when the port opens; skip the boot noise.
            time.sleep(2.0)
            link.reset_input_buffer()

            start = time.monotonic()
            window_start = start
            lo = hi = None

            while time.monotonic() - start < seconds:
                raw = link.readline().decode("ascii", "replace").strip()
                if not raw:
                    continue
                try:
                    value = int(raw)
                except ValueError:
                    continue

                t_ms = (time.monotonic() - start) * 1000.0
                samples.append(Sample(t_ms, value))
                if sink:
                    sink.write("%.1f,%d\n" % (t_ms, value))

                lo = value if lo is None else min(lo, value)
                hi = value if hi is None else max(hi, value)

                if not quiet and (time.monotonic() - window_start) * 1000.0 >= WINDOW_MS:
                    pp = hi - lo
                    sys.stdout.write("\r%4d  %s" % (pp, bar(pp, 300)))
                    sys.stdout.flush()
                    window_start = time.monotonic()
                    lo = hi = None

            if not quiet:
                sys.stdout.write("\n")
    finally:
        if sink:
            sink.close()

    return samples


# Rupert - Created function, prints the capture's figures and the suggested map() line
def report(samples, window_ms=WINDOW_MS):
    period = measure_sample_period(samples)
    windows = peak_to_peak_windows(samples, window_ms)
    stats = recommend(windows)

    print("samples          %d" % len(samples))
    if period is not None:
        print("sample period    %.1f ms  (%.0f Hz)"
              % (period, 1000.0 / period if period else 0))
    print("windows          %d of %.0f ms" % (stats["count"], window_ms))
    print()
    print("peak to peak     min %d, median %.0f, max %d"
          % (stats["min"], stats["median"], stats["max"]))
    print("noise floor      %d      (5th percentile)" % stats["floor"])
    print("loud level       %d      (95th percentile)" % stats["ceiling"])
    print()
    print("Suggested line for audio-visualiser-8x8.ino:")
    print()
    print("    int newVolumeLevel = map(peakToPeak, %d, %d, 0, %d);"
          % (stats["floor"], stats["ceiling"], MATRIX_ROWS))
    print()

    if stats["floor"] > 0:
        print("Mapping from %d rather than 0 is what stops the display glowing"
              % stats["floor"])
        print("in a quiet room: that much spread is present with no signal at all.")
        print()

    print("With these bounds this capture would have spent %.0f%% of its windows"
          % stats["dark_pct"])
    print("dark and clipped %.0f%% at full height." % stats["clipped_pct"])

    histogram(windows, stats)


# Rupert - Created function, shows how the capture spreads across the eight matrix rows
def histogram(windows, stats):
    floor, ceiling = stats["floor"], stats["ceiling"]
    counts = [0] * (MATRIX_ROWS + 1)
    for pp in windows:
        counts[level_for(pp, floor, ceiling)] += 1

    biggest = max(counts) or 1
    print()
    print("Column height distribution:")
    for level in range(MATRIX_ROWS, -1, -1):
        width = int(counts[level] / float(biggest) * 40)
        print("  %d  %-40s %5d" % (level, "#" * width, counts[level]))


# Rupert - Created function, command line options for a live capture or a replay
def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Work out map() bounds for the 8x8 audio visualiser.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--port", help="serial port of the board, e.g. /dev/cu.usbmodem1101")
    source.add_argument("--replay", metavar="FILE",
                        help="analyse a capture instead of reading the board")
    parser.add_argument("--baud", type=int, default=9600,
                        help="must match Serial.begin in the sketch (default: 9600)")
    parser.add_argument("--seconds", type=float, default=15.0,
                        help="how long to capture for (default: 15)")
    parser.add_argument("--record", metavar="FILE",
                        help="save the live capture for later replay")
    parser.add_argument("--window", type=float, default=WINDOW_MS,
                        help="sampling window in ms, matching the sketch (default: 50)")
    parser.add_argument("--sample-period", type=float, default=10.0,
                        help="assumed ms between readings, for captures without "
                             "timestamps (default: 10)")
    parser.add_argument("--quiet", action="store_true",
                        help="skip the live meter")
    args = parser.parse_args(argv)

    if args.replay:
        with open(args.replay) as handle:
            samples = parse_capture(handle, args.sample_period)
        if not samples:
            sys.exit("No readings found in %s" % args.replay)
    else:
        print("Capturing for %.0fs. Play something at the volume you want to "
              "fill the matrix." % args.seconds)
        samples = read_serial(args.port, args.baud, args.seconds,
                              args.record, args.quiet)
        if not samples:
            sys.exit("No readings arrived. Check the port, the baud rate, and "
                     "that the serial monitor is closed.")
        if args.record:
            print("Capture saved to %s" % args.record)
        print()

    report(samples, args.window)
    return 0


if __name__ == "__main__":
    sys.exit(main())
