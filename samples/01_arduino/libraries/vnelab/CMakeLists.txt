#==============================================================================
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
#
# Autodoc:   yes
#==============================================================================

# Host build of the vnelab Arduino library, for the tests in tests/cpp. The Arduino tools ignore this file:
# arduino-cli compiles src/ for the Uno on its own.

cmake_minimum_required(VERSION 3.20)
project(vnelab_arduino_library LANGUAGES CXX)

# Both layers build as the Uno does, gnu++11, so a newer C++ feature fails here before it reaches avr-gcc.
set(VNELAB_CXX_WARNINGS -Wall -Wextra -Werror)

#==============================================================================
#                     core/: plain C++11, no Arduino
#==============================================================================

# Built with no Arduino include path at all: an #include <Arduino.h> in core/ fails to compile here.
add_library(vnelab_core STATIC
    src/core/avoid_behavior.cpp
    src/core/car_modes.cpp
    src/core/deadman.cpp
    src/core/debouncer.cpp
    src/core/diff_drive.cpp
    src/core/median_window.cpp
    src/core/min_mean_window.cpp
    src/core/line_follower.cpp
    src/core/nec_decoder.cpp
    src/core/obstacle_guard.cpp
    src/core/pid.cpp
    src/core/ramp.cpp
    src/core/rate_loop.cpp
    src/core/script_player.cpp
    src/core/time_of_flight.cpp
)
target_include_directories(vnelab_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/src)
set_target_properties(vnelab_core PROPERTIES CXX_STANDARD 11 CXX_STANDARD_REQUIRED ON CXX_EXTENSIONS ON)
target_compile_options(vnelab_core PRIVATE ${VNELAB_CXX_WARNINGS})

#==============================================================================
#                     arduino/: needs an Arduino core
#==============================================================================

# On the host the core is the fake in tests/cpp/fake, a target named vnelab_fake_arduino.
if(TARGET vnelab_fake_arduino)
    add_library(vnelab_arduino STATIC
        src/arduino/button.cpp
        src/arduino/car_pin_map.cpp
        src/arduino/estop.cpp
        src/arduino/hbridge_motor.cpp
        src/arduino/ir_receiver.cpp
        src/arduino/line_sensors.cpp
        src/arduino/pin_map.cpp
        src/arduino/range_sensor.cpp
        src/arduino/status_lamp.cpp
        src/arduino/supply_monitor.cpp
        src/arduino/telemetry.cpp
    )
    target_link_libraries(vnelab_arduino PUBLIC vnelab_core vnelab_fake_arduino)
    set_target_properties(vnelab_arduino PROPERTIES CXX_STANDARD 11 CXX_STANDARD_REQUIRED ON CXX_EXTENSIONS ON)
    target_compile_options(vnelab_arduino PRIVATE ${VNELAB_CXX_WARNINGS})
endif()
