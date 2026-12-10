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

namespace vne {
namespace lab {

long echoUsToMm(unsigned int echo_us) noexcept {
    // us * m/s is micrometres of round trip; / 1000 for millimetres, / 2 for one way.
    return static_cast<long>(echo_us) * kSoundMps / 2000;
}

}  // namespace lab
}  // namespace vne
