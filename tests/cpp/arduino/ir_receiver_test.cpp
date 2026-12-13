/* ---------------------------------------------------------------------
 * Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
 * Licensed under the Apache License, Version 2.0 (the "License")
 *
 * Author:    Ajeet Singh Yadav
 * Created:   December 2026
 *
 * Autodoc:   yes
 * ----------------------------------------------------------------------
 */

#include "arduino/ir_receiver.h"

#include <gtest/gtest.h>

#include "arduino/car_pin_map.h"
#include "arduino_fake.h"

namespace vne {
namespace lab {

namespace {

constexpr uint8_t kPin = car_pins::kIrReceiver;  // D12, PB4, in the PCINT0 group.

// One burst of carrier: the receiver output falls at `at_us` and rises again 560 us later.
void burst(IrReceiver& receiver, unsigned long at_us) {
    fake::setMicros(at_us);
    fake::setInput(kPin, LOW);
    receiver.onPinChange();
    fake::setMicros(at_us + 560);
    fake::setInput(kPin, HIGH);
    receiver.onPinChange();
}

// One level change at `at_us`.
void edge(IrReceiver& receiver, unsigned long at_us, int level) {
    fake::setMicros(at_us);
    fake::setInput(kPin, level);
    receiver.onPinChange();
}

// A whole NEC frame: the lead, then 32 bits, then the stop burst. With `is_flickering` the 9 ms lead burst goes HIGH
// for 208 us at 1136 us, as the bench probe recorded on a weak signal.
void sendFrame(IrReceiver& receiver, unsigned long start_us, uint8_t command, bool is_flickering = false) {
    const uint32_t frame = 0x0000FF00U | (static_cast<uint32_t>(command) << 16)
                           | (static_cast<uint32_t>(static_cast<uint8_t>(~command)) << 24);
    unsigned long t = start_us;
    if (is_flickering) {
        edge(receiver, t, LOW);
        edge(receiver, t + 1136, HIGH);
        edge(receiver, t + 1344, LOW);
        edge(receiver, t + 9000, HIGH);
    } else {
        burst(receiver, t);
    }
    t += 13500;
    burst(receiver, t);
    for (int i = 0; i < 32; ++i) {
        t += ((frame >> i) & 1U) != 0U ? 2250 : 1125;
        burst(receiver, t);
    }
}

void sendRepeat(IrReceiver& receiver, unsigned long start_us) {
    burst(receiver, start_us);
    burst(receiver, start_us + 11250);
}

class IrReceiverTest : public ::testing::Test {
   protected:
    void SetUp() override {
        fake::reset();
        fake::setInput(kPin, HIGH);  // The module idles high.
    }
};

}  // namespace

TEST_F(IrReceiverTest, BeginMakesTheReceiverPinAnInputAndEnablesOnlyItsInterrupt) {
    IrReceiver receiver(kPin);

    receiver.begin();

    EXPECT_EQ(fake::mode(kPin), INPUT);
    EXPECT_EQ(PCMSK0, 1U << 4);  // D12 is PB4
    EXPECT_EQ(PCICR, 1U << 0);   // group 0: D8 to D13
    EXPECT_EQ(PCMSK1, 0U);
    EXPECT_EQ(PCMSK2, 0U);
}

TEST_F(IrReceiverTest, DecodesAFrameIntoTheMailbox) {
    IrReceiver receiver(kPin);
    receiver.begin();
    NecCode code{0, 0, false};

    EXPECT_FALSE(receiver.take(code));
    sendFrame(receiver, 1000, 0x46);

    ASSERT_TRUE(receiver.take(code));
    EXPECT_EQ(code.address, 0x00);
    EXPECT_EQ(code.command, 0x46);
    EXPECT_FALSE(code.is_repeat);
    EXPECT_FALSE(receiver.take(code));  // taken once
}

TEST_F(IrReceiverTest, ARepeatFollowsAFrame) {
    IrReceiver receiver(kPin);
    receiver.begin();
    NecCode code{0, 0, false};
    sendFrame(receiver, 1000, 0x15);
    ASSERT_TRUE(receiver.take(code));

    sendRepeat(receiver, 109000);

    ASSERT_TRUE(receiver.take(code));
    EXPECT_TRUE(code.is_repeat);
    EXPECT_EQ(code.command, 0x15);
}

TEST_F(IrReceiverTest, ARepeatDoesNotReplaceAPressNotYetTaken) {
    IrReceiver receiver(kPin);
    receiver.begin();
    NecCode code{0, 0, false};
    sendFrame(receiver, 1000, 0x16);

    sendRepeat(receiver, 109000);  // the loop was late and has not taken the press

    ASSERT_TRUE(receiver.take(code));
    EXPECT_FALSE(code.is_repeat);
    EXPECT_EQ(code.command, 0x16);
}

TEST_F(IrReceiverTest, ANewPressReplacesAnUntakenOne) {
    IrReceiver receiver(kPin);
    receiver.begin();
    NecCode code{0, 0, false};
    sendFrame(receiver, 1000, 0x16);

    sendFrame(receiver, 200000, 0x19);

    ASSERT_TRUE(receiver.take(code));
    EXPECT_EQ(code.command, 0x19);
}

TEST_F(IrReceiverTest, AFlickerInsideTheLeadDoesNotLoseThePress) {
    IrReceiver receiver(kPin);
    receiver.begin();
    NecCode code{0, 0, false};

    sendFrame(receiver, 1000, 0x46, true);

    ASSERT_TRUE(receiver.take(code));
    EXPECT_EQ(code.command, 0x46);
    EXPECT_FALSE(code.is_repeat);
}

TEST_F(IrReceiverTest, ARisingEdgeAloneIsIgnored) {
    IrReceiver receiver(kPin);
    receiver.begin();
    NecCode code{0, 0, false};

    fake::setInput(kPin, HIGH);
    receiver.onPinChange();
    receiver.onPinChange();

    EXPECT_FALSE(receiver.take(code));
}

}  // namespace lab
}  // namespace vne
