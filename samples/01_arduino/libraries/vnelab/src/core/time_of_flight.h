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
 * @file time_of_flight.h
 * @brief Echo time to distance: sound goes out and back, so the distance is half the round trip.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/09_ultrasonic.
 */

#include <stdint.h>

namespace vne {
namespace lab {

/** @brief The speed of sound in dry air at about 20 C, in metres per second. It rises about 0.6 m/s per degree. */
constexpr long kSoundMps = 343;

/**
 * @brief Convert a round-trip echo time to millimetres, in whole numbers.
 * @return echo_us * 343 / 2000, rounded down.
 */
long echoUsToMm(unsigned int echo_us) noexcept;

}  // namespace lab
}  // namespace vne
