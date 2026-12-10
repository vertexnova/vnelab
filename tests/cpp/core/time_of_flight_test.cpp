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

#include "core/time_of_flight.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

TEST(TimeOfFlightTest, HalfTheRoundTripAtTheSpeedOfSound) {
    EXPECT_EQ(echoUsToMm(2917), 500L);  // 2917 us * 343 m/s / 2 = 500.3 mm.
}

TEST(TimeOfFlightTest, NoEchoIsZero) {
    EXPECT_EQ(echoUsToMm(0), 0L);
}

TEST(TimeOfFlightTest, TheLongestEchoDoesNotOverflow) {
    EXPECT_EQ(echoUsToMm(65535), 11239L);  // The largest unsigned int on the Uno.
}

}  // namespace lab
}  // namespace vne
