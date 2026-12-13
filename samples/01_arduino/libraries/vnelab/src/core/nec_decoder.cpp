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

namespace vne {
namespace lab {

namespace {

// The edge-to-edge times of the protocol with about 8 percent either side, in microseconds. The windows must not
// overlap: a bit 0 is 1125 and a bit 1 is 2250, so a short glitch and a long gap both fall outside.
constexpr uint32_t kLeadMinUs = 12400;  // 13500 nominal.
constexpr uint32_t kLeadMaxUs = 14600;
constexpr uint32_t kRepeatMinUs = 10300;  // 11250 nominal.
constexpr uint32_t kRepeatMaxUs = 12200;
constexpr uint32_t kZeroMinUs = 800;  // 1125 nominal.
constexpr uint32_t kZeroMaxUs = 1500;
constexpr uint32_t kOneMinUs = 1800;  // 2250 nominal.
constexpr uint32_t kOneMaxUs = 2700;
constexpr uint32_t kMinGapUs = 300;           // Shorter than any NEC gap (562.5 us): a flicker inside a burst.
constexpr uint32_t kRepeatWindowUs = 130000;  // A repeat comes about 108 ms after the frame or repeat before it.
constexpr uint8_t kBitCount = 32;

bool within(uint32_t value, uint32_t min_value, uint32_t max_value) noexcept {
    return value >= min_value && value <= max_value;
}

}  // namespace

NecDecoder::NecDecoder() noexcept
    : state_(State::eIdle)
    , last_edge_us_(0)
    , last_start_us_(0)
    , frame_start_us_(0)
    , bits_(0)
    , bit_count_(0)
    , has_frame_(false)
    , last_address_(0)
    , last_command_(0)
    , last_rise_us_(0)
    , has_rise_(false) {}

void NecDecoder::restartAt(uint32_t edge_us) noexcept {
    state_ = State::eLead;
    last_edge_us_ = edge_us;
    bits_ = 0;
    bit_count_ = 0;
}

bool NecDecoder::onFallingEdge(unsigned long now_us, NecCode& out) noexcept {
    const uint32_t now = static_cast<uint32_t>(now_us);

    // Unsigned subtraction is right across the wrap at 2^32.
    if (has_rise_) {
        has_rise_ = false;
        if (now - last_rise_us_ < kMinGapUs) {
            return false;  // The burst flickered and goes on: its first falling edge still times it.
        }
    }

    if (state_ == State::eIdle) {
        restartAt(now);
        return false;
    }

    const uint32_t interval_us = now - last_edge_us_;

    if (state_ == State::eLead) {
        if (within(interval_us, kLeadMinUs, kLeadMaxUs)) {
            // Not yet the repeat window's start: a frame that fails its checks must not open it for the last code.
            frame_start_us_ = last_edge_us_;
            last_edge_us_ = now;
            bits_ = 0;
            bit_count_ = 0;
            state_ = State::eBits;
            return false;
        }
        if (within(interval_us, kRepeatMinUs, kRepeatMaxUs)) {
            const bool is_in_time = (last_edge_us_ - last_start_us_) <= kRepeatWindowUs;
            const bool is_valid = has_frame_ && is_in_time;
            if (is_valid) {
                last_start_us_ = last_edge_us_;
            }
            state_ = State::eIdle;  // The next edge is the lead of whatever comes next.
            if (is_valid) {
                out.address = last_address_;
                out.command = last_command_;
                out.is_repeat = true;
                return true;
            }
            return false;
        }
        restartAt(now);  // Not a lead: this edge may be the start of one.
        return false;
    }

    // State::eBits: the interval since the last edge is one bit.
    uint32_t bit = 0;
    if (within(interval_us, kZeroMinUs, kZeroMaxUs)) {
        bit = 0;
    } else if (within(interval_us, kOneMinUs, kOneMaxUs)) {
        bit = 1;
    } else {
        restartAt(now);
        return false;
    }
    bits_ |= bit << bit_count_;
    ++bit_count_;
    last_edge_us_ = now;
    if (bit_count_ < kBitCount) {
        return false;
    }

    // The 32nd bit is timed by the stop burst's edge, so the frame is complete here.
    state_ = State::eIdle;
    const uint8_t command = static_cast<uint8_t>(bits_ >> 16);
    const uint8_t command_inverse = static_cast<uint8_t>(bits_ >> 24);
    if (static_cast<uint8_t>(command ^ command_inverse) != 0xFF) {
        return false;
    }
    has_frame_ = true;
    last_start_us_ = frame_start_us_;
    last_address_ = static_cast<uint8_t>(bits_);
    last_command_ = command;
    out.address = last_address_;
    out.command = last_command_;
    out.is_repeat = false;
    return true;
}

void NecDecoder::onRisingEdge(unsigned long now_us) noexcept {
    last_rise_us_ = static_cast<uint32_t>(now_us);
    has_rise_ = true;
}

}  // namespace lab
}  // namespace vne
