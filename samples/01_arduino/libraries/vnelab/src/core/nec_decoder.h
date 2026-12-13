#pragma once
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

/**
 * @file nec_decoder.h
 * @brief Decode the NEC infrared remote protocol from the times of the receiver's falling edges.
 *
 * An IR receiver module (a TSOP-style part) demodulates the 38 kHz carrier and idles HIGH; each burst of carrier
 * pulls its output LOW. NEC sends a lead burst, then 32 bits, each a 562.5 us burst followed by a gap: 562.5 us for a
 * 0 and 1687.5 us for a 1. The bytes are address, address inverted, command, command inverted, each LSB first.
 * Measured from one falling edge to the next, a bit is therefore 1.125 ms (0) or 2.25 ms (1) and the lead is 13.5 ms.
 * Holding a key sends a short repeat frame, a 9 ms burst and a 2.25 ms gap (11.25 ms between its two edges), about
 * every 108 ms, instead of the whole code again.
 *
 * A weak signal makes the receiver's output flicker: a burst goes HIGH for a moment and LOW again, which looks like a
 * new edge in the middle of the 9 ms lead. Fed the rising edges as well, the decoder ignores a falling edge that comes
 * less than 300 us after a rising one: no gap in NEC is that short (the shortest is 562.5 us), so the burst went on.
 *
 * Plain C++11, no Arduino, integers only: the decoder runs in an interrupt. Born in samples/01_arduino/10_smart_car.
 */

#include <stdint.h>

namespace vne {
namespace lab {

/** @brief One decoded NEC code. A repeat carries the address and command of the frame it repeats. */
struct NecCode {
    uint8_t address;
    uint8_t command;
    bool is_repeat;
};

/**
 * @brief Turns falling-edge times into NecCode values, one edge at a time.
 *
 * Times are in microseconds and may wrap at 2^32. An edge that fits no part of a frame (a glitch, a gap, a frame of
 * another protocol) starts the search again from that edge, so the decoder resynchronises on the next lead.
 *
 * @warning onFallingEdge() is meant to run inside an interrupt: it does only integer work and touches no pin.
 */
class NecDecoder {
   public:
    NecDecoder() noexcept;

    /**
     * @brief Feed the time of one falling edge.
     * @param now_us The edge time.
     * @param out Set when this edge completes a code.
     * @return true when `out` holds a new code: a frame whose command byte matches its inverse, or a repeat within
     *         130 ms of the last frame or repeat.
     */
    bool onFallingEdge(unsigned long now_us, NecCode& out) noexcept;

    /**
     * @brief Feed the time of one rising edge, the end of a burst. Optional: without it every falling edge counts.
     * @param now_us The edge time. The next falling edge is ignored if it comes less than 300 us later.
     */
    void onRisingEdge(unsigned long now_us) noexcept;

   private:
    enum class State : uint8_t { eIdle = 0, eLead = 1, eBits = 2 };

    void restartAt(uint32_t edge_us) noexcept;

    State state_;
    uint32_t last_edge_us_;    // The edge before this one.
    uint32_t last_start_us_;   // The lead edge of the last valid frame or repeat: the repeat window runs from it.
    uint32_t frame_start_us_;  // The lead edge of the frame being read, kept until the frame passes its checks.
    uint32_t bits_;            // The bits so far, bit 0 first.
    uint8_t bit_count_;        // Bits received in this frame.
    bool has_frame_;           // A valid frame has come since power-up, so a repeat means something.
    uint8_t last_address_;     // The last valid frame's address.
    uint8_t last_command_;     // The last valid frame's command.
    uint32_t last_rise_us_;    // The last rising edge, if has_rise_.
    bool has_rise_;            // A rising edge came after the last falling edge.
};

}  // namespace lab
}  // namespace vne
