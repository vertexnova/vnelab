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

#include "core/nec_decoder.h"

#include <gtest/gtest.h>

#include <cmath>
#include <cstddef>
#include <vector>

namespace vne {
namespace lab {

namespace {

// The falling edges of one NEC frame: the lead's edge, the first bit's edge, then one edge per bit (the last one is
// the stop burst). `scale` stretches every interval to test the timing windows.
std::vector<unsigned long> frameEdges(unsigned long start_us, uint32_t frame, double scale = 1.0) {
    std::vector<unsigned long> edges;
    double t = static_cast<double>(start_us);
    edges.push_back(static_cast<unsigned long>(t));
    t += 13500.0 * scale;
    edges.push_back(static_cast<unsigned long>(t));
    for (int i = 0; i < 32; ++i) {
        t += (((frame >> i) & 1U) != 0U ? 2250.0 : 1125.0) * scale;
        edges.push_back(static_cast<unsigned long>(t));
    }
    return edges;
}

uint32_t frameOf(uint8_t address, uint8_t command) {
    return static_cast<uint32_t>(address) | (static_cast<uint32_t>(static_cast<uint8_t>(~address)) << 8)
           | (static_cast<uint32_t>(command) << 16) | (static_cast<uint32_t>(static_cast<uint8_t>(~command)) << 24);
}

std::vector<unsigned long> repeatEdges(unsigned long start_us) {
    return {start_us, start_us + 11250};
}

// Feed every edge; return how many produced a code, and keep the last one.
int feed(NecDecoder& decoder, const std::vector<unsigned long>& edges, NecCode& last) {
    int codes = 0;
    for (const unsigned long edge : edges) {
        NecCode code{0, 0, false};
        if (decoder.onFallingEdge(edge, code)) {
            ++codes;
            last = code;
        }
    }
    return codes;
}

uint8_t reverseBits(uint8_t value) {
    uint8_t out = 0;
    for (int i = 0; i < 8; ++i) {
        out = static_cast<uint8_t>((out << 1) | ((value >> i) & 1U));
    }
    return out;
}

}  // namespace

TEST(NecDecoderTest, DecodesAFrameOnItsLastEdge) {
    NecDecoder decoder;
    NecCode code{0, 0, false};
    const std::vector<unsigned long> edges = frameEdges(1000, frameOf(0x00, 0x46));

    ASSERT_EQ(edges.size(), 34u);
    for (size_t i = 0; i + 1 < edges.size(); ++i) {
        EXPECT_FALSE(decoder.onFallingEdge(edges[i], code)) << "edge " << i;
    }
    EXPECT_TRUE(decoder.onFallingEdge(edges.back(), code));
    EXPECT_EQ(code.address, 0x00);
    EXPECT_EQ(code.command, 0x46);
    EXPECT_FALSE(code.is_repeat);
}

TEST(NecDecoderTest, DecodesEveryButtonOfTheKitRemote) {
    // The kit's sketches keep each code as the 32 bits in arrival order, so the command byte is bit-reversed in the
    // third byte. The right column is the standard NEC command byte.
    struct Button {
        uint32_t kit_value;
        uint8_t command;
    };
    const Button buttons[] = {
        {0x00FF629D, 0x46},
        {0x00FFA857, 0x15},
        {0x00FF22DD, 0x44},
        {0x00FFC23D, 0x43},
        {0x00FF02FD, 0x40},
        {0x00FF6897, 0x16},
        {0x00FF9867, 0x19},
        {0x00FFB04F, 0x0D},
        {0x00FF30CF, 0x0C},
        {0x00FF18E7, 0x18},
        {0x00FF7A85, 0x5E},
        {0x00FF10EF, 0x08},
        {0x00FF38C7, 0x1C},
        {0x00FF5AA5, 0x5A},
        {0x00FF4AB5, 0x52},
        {0x00FF42BD, 0x42},
        {0x00FF52AD, 0x4A},
    };

    unsigned long start_us = 0;
    for (const Button& button : buttons) {
        EXPECT_EQ(reverseBits(static_cast<uint8_t>(button.kit_value >> 8)), button.command)
            << std::hex << button.kit_value;

        NecDecoder decoder;
        NecCode code{0, 0, false};
        ASSERT_EQ(feed(decoder, frameEdges(start_us, frameOf(0x00, button.command)), code), 1);
        EXPECT_EQ(code.address, 0x00);
        EXPECT_EQ(code.command, button.command);
        start_us += 200000;
    }
}

TEST(NecDecoderTest, AFrameIsFollowedByRepeatsOfTheSameCode) {
    NecDecoder decoder;
    NecCode code{0, 0, false};
    ASSERT_EQ(feed(decoder, frameEdges(0, frameOf(0x00, 0x46)), code), 1);

    for (int i = 1; i <= 3; ++i) {
        NecCode repeat{0, 0, false};
        ASSERT_EQ(feed(decoder, repeatEdges(static_cast<unsigned long>(i) * 108000), repeat), 1) << "repeat " << i;
        EXPECT_TRUE(repeat.is_repeat);
        EXPECT_EQ(repeat.address, 0x00);
        EXPECT_EQ(repeat.command, 0x46);
    }
}

TEST(NecDecoderTest, ARepeatWithNoFrameBeforeIsIgnored) {
    NecDecoder decoder;
    NecCode code{0, 0, false};

    EXPECT_EQ(feed(decoder, repeatEdges(5000), code), 0);
}

TEST(NecDecoderTest, ARepeatTooLongAfterTheFrameIsIgnored) {
    NecDecoder decoder;
    NecCode code{0, 0, false};
    ASSERT_EQ(feed(decoder, frameEdges(0, frameOf(0x00, 0x46)), code), 1);

    EXPECT_EQ(feed(decoder, repeatEdges(300000), code), 0);
}

TEST(NecDecoderTest, ACommandThatDoesNotMatchItsInverseIsRejected) {
    NecDecoder decoder;
    NecCode code{0, 0, false};
    const uint32_t bad = (frameOf(0x00, 0x46) & 0x00FFFFFFU) | (static_cast<uint32_t>(0x46) << 24);

    EXPECT_EQ(feed(decoder, frameEdges(0, bad), code), 0);
}

TEST(NecDecoderTest, AGlitchInsideAFrameMakesItStartAgain) {
    NecDecoder decoder;
    NecCode code{0, 0, false};
    std::vector<unsigned long> broken = frameEdges(0, frameOf(0x00, 0x46));
    broken.resize(12);
    broken.push_back(broken.back() + 300);  // a stray edge 300 us after the last

    EXPECT_EQ(feed(decoder, broken, code), 0);
    EXPECT_EQ(feed(decoder, frameEdges(100000, frameOf(0x00, 0x15)), code), 1);
    EXPECT_EQ(code.command, 0x15);
}

// Up, then Down whose frame arrives broken: Down's repeats must not count as Up's, or the car would drive forward.
TEST(NecDecoderTest, ARejectedFrameDoesNotOpenARepeatWindowForTheLastCode) {
    NecDecoder decoder;
    NecCode code{0, 0, false};
    ASSERT_EQ(feed(decoder, frameEdges(0, frameOf(0x00, 0x46)), code), 1);
    const uint32_t bad = (frameOf(0x00, 0x15) & 0x00FFFFFFU) | (static_cast<uint32_t>(0x15) << 24);

    EXPECT_EQ(feed(decoder, frameEdges(500000, bad), code), 0);
    EXPECT_EQ(feed(decoder, repeatEdges(608000), code), 0);
    EXPECT_EQ(feed(decoder, repeatEdges(716000), code), 0);
}

TEST(NecDecoderTest, AFrameBrokenMidwayDoesNotOpenARepeatWindowForTheLastCode) {
    NecDecoder decoder;
    NecCode code{0, 0, false};
    ASSERT_EQ(feed(decoder, frameEdges(0, frameOf(0x00, 0x46)), code), 1);
    std::vector<unsigned long> broken = frameEdges(500000, frameOf(0x00, 0x15));
    broken.resize(12);  // the rest of the frame is lost

    EXPECT_EQ(feed(decoder, broken, code), 0);
    EXPECT_EQ(feed(decoder, repeatEdges(608000), code), 0);
}

TEST(NecDecoderTest, AcceptsTimingEightPercentFastOrSlow) {
    for (const double scale : {0.92, 1.08}) {
        NecDecoder decoder;
        NecCode code{0, 0, false};

        EXPECT_EQ(feed(decoder, frameEdges(0, frameOf(0x00, 0x1C), scale), code), 1) << "scale " << scale;
        EXPECT_EQ(code.command, 0x1C);
    }
}

TEST(NecDecoderTest, RejectsTimingThirtyPercentOff) {
    for (const double scale : {0.7, 1.3}) {
        NecDecoder decoder;
        NecCode code{0, 0, false};

        EXPECT_EQ(feed(decoder, frameEdges(0, frameOf(0x00, 0x1C), scale), code), 0) << "scale " << scale;
    }
}

TEST(NecDecoderTest, DecodesAcrossTheWrapOfTheMicrosecondClock) {
    NecDecoder decoder;
    NecCode code{0, 0, false};
    std::vector<unsigned long> edges = frameEdges(0xFFFFFFFFUL - 20000UL, frameOf(0x00, 0x5A));
    for (unsigned long& edge : edges) {
        edge &= 0xFFFFFFFFUL;  // the Uno's micros() wraps at 2^32
    }

    EXPECT_EQ(feed(decoder, edges, code), 1);
    EXPECT_EQ(code.command, 0x5A);
}

// The bench probe's press at 6.0 s: a clean frame whose 9 ms lead went HIGH for 208 us at 1136 us.
TEST(NecDecoderTest, AFlickerInsideTheLeadIsIgnoredWhenRisingEdgesAreFed) {
    const std::vector<unsigned long> falls = frameEdges(0, frameOf(0x00, 0x46));
    NecCode code{0, 0, false};
    NecDecoder decoder;
    int codes = 0;

    EXPECT_FALSE(decoder.onFallingEdge(falls[0], code));
    decoder.onRisingEdge(1136);
    EXPECT_FALSE(decoder.onFallingEdge(1344, code));
    decoder.onRisingEdge(9000);
    for (std::size_t i = 1; i < falls.size(); ++i) {
        codes += decoder.onFallingEdge(falls[i], code) ? 1 : 0;
        decoder.onRisingEdge(falls[i] + 560);
    }

    EXPECT_EQ(codes, 1);
    EXPECT_EQ(code.command, 0x46);
    EXPECT_FALSE(code.is_repeat);
}

TEST(NecDecoderTest, WithoutRisingEdgesTheSameFlickerLosesTheFrame) {
    std::vector<unsigned long> falls = frameEdges(0, frameOf(0x00, 0x46));
    falls.insert(falls.begin() + 1, 1344);
    NecDecoder decoder;
    NecCode code{0, 0, false};

    EXPECT_EQ(feed(decoder, falls, code), 0);
}

// Every burst ends 300 us before the next falling edge: the shortest gap that still counts.
TEST(NecDecoderTest, AGapOfThreeHundredMicrosecondsStillCounts) {
    const std::vector<unsigned long> falls = frameEdges(0, frameOf(0x00, 0x19));
    NecDecoder decoder;
    NecCode code{0, 0, false};
    int codes = 0;

    for (std::size_t i = 0; i < falls.size(); ++i) {
        codes += decoder.onFallingEdge(falls[i], code) ? 1 : 0;
        if (i + 1 < falls.size()) {
            decoder.onRisingEdge(falls[i + 1] - 300);
        }
    }

    EXPECT_EQ(codes, 1);
    EXPECT_EQ(code.command, 0x19);
}

TEST(NecDecoderTest, DecodesTwoFramesInARow) {
    NecDecoder decoder;
    NecCode code{0, 0, false};

    EXPECT_EQ(feed(decoder, frameEdges(0, frameOf(0x00, 0x46)), code), 1);
    EXPECT_EQ(code.command, 0x46);
    EXPECT_EQ(feed(decoder, frameEdges(400000, frameOf(0x00, 0x15)), code), 1);
    EXPECT_EQ(code.command, 0x15);
}

}  // namespace lab
}  // namespace vne
