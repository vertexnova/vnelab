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
 * @file vnelab.h
 * @brief One include for every module of the vnelab Arduino library.
 *
 * core/ is plain C++11 with no Arduino: the rules (debounce, rate, ramp, filters). It builds and tests anywhere.
 * arduino/ is the part that touches pins, interrupts and Serial. Each module has a host test in tests/cpp/.
 */

// The rules: plain C++11, no Arduino.
#include "core/avoid_behavior.h"
#include "core/car_modes.h"
#include "core/deadman.h"
#include "core/debouncer.h"
#include "core/diff_drive.h"
#include "core/median_window.h"
#include "core/line_follower.h"
#include "core/min_mean_window.h"
#include "core/nec_decoder.h"
#include "core/obstacle_guard.h"
#include "core/pid.h"
#include "core/ramp.h"
#include "core/rate_loop.h"
#include "core/script_player.h"
#include "core/time_of_flight.h"

// The board: pins, interrupts, Serial.
#include "arduino/button.h"
#include "arduino/car_pin_map.h"
#include "arduino/estop.h"
#include "arduino/hbridge_motor.h"
#include "arduino/ir_receiver.h"
#include "arduino/line_sensors.h"
#include "arduino/pin_map.h"
#include "arduino/range_sensor.h"
#include "arduino/status_lamp.h"
#include "arduino/supply_monitor.h"
#include "arduino/telemetry.h"
