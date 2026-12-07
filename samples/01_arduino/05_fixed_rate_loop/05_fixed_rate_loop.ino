// 05_fixed_rate_loop: run the same fake control step at 50 Hz under four schedulers and measure each on the board.
//
//   mode:2,dt_us:20012,err_us:-8,work_us:4004
//
// mode     0 delay(), 1 millis() with last = now, 2 millis() with next += period, 3 micros() with next += period
// dt_us    microseconds from the start of the previous tick to the start of this one (the period, if on time)
// err_us   microseconds this tick started after its place on the ideal 50 Hz grid, counted from the start of the
//          mode. Drift shows as a trend in this number, jitter as noise around the trend.
// work_us  microseconds the fake work took (the busy-wait, plus a stall every kStallEveryTicks ticks)
//
// The sketch cycles through the four modes, kModeUs each, and repeats. Set kHoldMode to 0 to 3 to stay in one.
//
// Circuit: the 00_blink lamp. A2 -> LED long leg -> LED short leg -> 1k -> GND. The lamp is the heartbeat: it
// toggles every kRateHz / 2 ticks, so it blinks at 1 Hz when the loop keeps its rate and slower when it does not.
//
// Every timestamp is taken on the board with micros(). Timestamps made on the host carry USB and operating system
// jitter, so they cannot tell a 20 us wobble from a 2 ms one.

#include <VneLab.h>

// Pins come from the track pin map in ../README.md.
constexpr int kLampPin = A2;

constexpr unsigned long kRateHz = 50;
constexpr unsigned long kPeriodUs = 1000000UL / kRateHz;
// Modes 1 and 2 count in whole milliseconds, so the period must be a whole number of them.
static_assert(1000000UL % kRateHz == 0 && (1000000UL / kRateHz) % 1000UL == 0,
              "kRateHz must divide 1000 so the period is a whole number of milliseconds");
static_assert(kRateHz >= 2, "kRateHz must be at least 2 Hz so the heartbeat has a half period");
constexpr unsigned long kPeriodMs = kPeriodUs / 1000UL;
constexpr unsigned long kHeartbeatTicks = kRateHz / 2;  // Half of a 1 s blink.

// The fake control step: a busy-wait stands in for reading a sensor and computing an action.
constexpr unsigned long kWorkUs = 4000;
// Now and then a step runs long, like a slow sensor read. It is longer than the period on purpose: the schedulers
// only differ when a tick is late.
constexpr unsigned long kStallUs = 25000;
constexpr unsigned long kStallEveryTicks = 20;

constexpr int kModeDelay = 0;
constexpr int kModeMillisLastNow = 1;
constexpr int kModeMillisNextPlus = 2;
constexpr int kModeMicrosNextPlus = 3;
constexpr int kModeCount = 4;
constexpr unsigned long kModeUs = 5000000UL;
// -1 cycles through the modes. 0 to 3 stays in that mode.
constexpr int kHoldMode = -1;
static_assert(kHoldMode >= -1 && kHoldMode < kModeCount, "kHoldMode must be -1 or 0 to 3");

// What a scheduler needs to know between ticks. Kept apart from loop() so it can move into a library later.
struct Schedule {
    int mode;
    unsigned long mode_start_us;  // When this mode began, on the micros() clock.
    unsigned long tick_in_mode;   // Ticks run since the mode began.
    unsigned long last_ms;        // Mode 1: when the last tick fired.
    unsigned long next_ms;        // Mode 2: when the next tick is due.
    unsigned long next_us;        // Mode 3: when the next tick is due.
};

Schedule gSchedule = {0, 0, 0, 0, 0, 0};

// Start a mode. The first tick is due at once, so a mode never begins with a long wait.
void beginMode(int mode) {
    const unsigned long now_us = micros();
    gSchedule.mode = mode;
    gSchedule.mode_start_us = now_us;
    gSchedule.tick_in_mode = 0;
    gSchedule.last_ms = millis() - kPeriodMs;
    gSchedule.next_ms = millis();
    gSchedule.next_us = now_us;
}

// True when the loop should run a tick now. It also books the next one, which is the whole difference between the
// modes. Unsigned subtraction stays correct when millis() or micros() wraps; the long cast reads "already due".
bool tickDue() {
    switch (gSchedule.mode) {
        case kModeDelay:
            return true;  // loop() sleeps in delay() instead of asking the clock.
        case kModeMillisLastNow: {
            const unsigned long now_ms = millis();
            if (now_ms - gSchedule.last_ms < kPeriodMs) {
                return false;
            }
            gSchedule.last_ms = now_ms;  // A late tick moves every later one with it: the lateness is never repaid.
            return true;
        }
        case kModeMillisNextPlus:
            if (static_cast<long>(millis() - gSchedule.next_ms) < 0) {
                return false;
            }
            gSchedule.next_ms += kPeriodMs;  // The grid does not move. A late tick is followed by a short wait.
            return true;
        default:
            if (static_cast<long>(micros() - gSchedule.next_us) < 0) {
                return false;
            }
            gSchedule.next_us += kPeriodUs;
            return true;
    }
}

// Busy-wait for `duration_us`. Returns how long it really took.
unsigned long doWork(unsigned long duration_us) {
    const unsigned long started_us = micros();
    while (micros() - started_us < duration_us) {
    }
    return micros() - started_us;
}

// Runs once after power-on or reset.
void setup() {
    // The lamp output first, in a safe state.
    pinMode(kLampPin, OUTPUT);
    digitalWrite(kLampPin, LOW);

    Serial.begin(115200);
    beginMode(kHoldMode >= 0 ? kHoldMode : 0);
}

// Runs forever after setup(). Mode 0 sleeps inside delay(); the others poll the clock and return at once.
void loop() {
    static unsigned long prev_start_us = 0;
    static bool first_tick = true;
    static unsigned long heartbeat_ticks = 0;
    static bool lamp_on = false;

    if (kHoldMode < 0 && micros() - gSchedule.mode_start_us >= kModeUs) {
        beginMode((gSchedule.mode + 1) % kModeCount);
    }
    if (!tickDue()) {
        return;
    }

    // Take the time before anything else, so the work and the printing do not move what is measured.
    const unsigned long start_us = micros();
    if (first_tick) {
        prev_start_us = start_us;
        first_tick = false;
    }
    const long dt_us = static_cast<long>(start_us - prev_start_us);
    const long err_us = static_cast<long>(start_us - (gSchedule.mode_start_us + gSchedule.tick_in_mode * kPeriodUs));
    prev_start_us = start_us;

    const bool stall = (gSchedule.tick_in_mode % kStallEveryTicks) == kStallEveryTicks - 1;
    const unsigned long work_us = doWork(stall ? kWorkUs + kStallUs : kWorkUs);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("mode"), static_cast<long>(gSchedule.mode)).add(F("dt_us"), dt_us);
    line.add(F("err_us"), err_us).add(F("work_us"), static_cast<long>(work_us));
    line.end();

    // The heartbeat counts ticks, not seconds: a loop that falls behind blinks slowly, which is the point.
    if (++heartbeat_ticks >= kHeartbeatTicks) {
        heartbeat_ticks = 0;
        lamp_on = !lamp_on;
        digitalWrite(kLampPin, lamp_on ? HIGH : LOW);
    }

    ++gSchedule.tick_in_mode;
    if (gSchedule.mode == kModeDelay) {
        delay(kPeriodMs);  // Mode 0: the period is this delay plus everything above, so it never reaches 50 Hz.
    }
}
