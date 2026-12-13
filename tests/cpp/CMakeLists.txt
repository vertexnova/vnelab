#==============================================================================
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
#
# Autodoc:   yes
#==============================================================================

# Host tests for the vnelab Arduino library (GoogleTest). From the repo root:
#   cmake -S tests/cpp -B build/cpp && cmake --build build/cpp && ctest --test-dir build/cpp --output-on-failure
# The layout mirrors the library: core/<module>_test.cpp and arduino/<module>_test.cpp.

cmake_minimum_required(VERSION 3.20)
project(vnelab_cpp_tests LANGUAGES CXX)

enable_testing()

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)  # For clang-tidy and the editor.

#==============================================================================
#                              Google Test Setup                               #
#==============================================================================

include(FetchContent)
FetchContent_Declare(googletest
    URL https://github.com/google/googletest/archive/refs/tags/v1.15.2.tar.gz
    URL_HASH SHA256=7b42b4d6ed48810c5362c265a17faebe90dc2373c885e5216439d37927f02926
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE
)
set(INSTALL_GTEST OFF CACHE BOOL "" FORCE)
set(BUILD_GMOCK OFF CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)

#==============================================================================
#                     The fake Arduino core and the library                     #
#==============================================================================

add_library(vnelab_fake_arduino STATIC fake/arduino_fake.cpp)
target_include_directories(vnelab_fake_arduino PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/fake)
set_target_properties(vnelab_fake_arduino PROPERTIES CXX_STANDARD 11 CXX_STANDARD_REQUIRED ON CXX_EXTENSIONS ON)

add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../../samples/01_arduino/libraries/vnelab vnelab)

#==============================================================================
#                                  The tests                                   #
#==============================================================================

add_executable(vnelab_cpp_tests
    core/avoid_behavior_test.cpp
    core/car_modes_test.cpp
    core/deadman_test.cpp
    core/debouncer_test.cpp
    core/diff_drive_test.cpp
    core/median_window_test.cpp
    core/min_mean_window_test.cpp
    core/line_follower_test.cpp
    core/nec_decoder_test.cpp
    core/obstacle_guard_test.cpp
    core/pid_test.cpp
    core/ramp_test.cpp
    core/rate_loop_test.cpp
    core/script_player_test.cpp
    core/time_of_flight_test.cpp
    arduino/button_test.cpp
    arduino/car_pin_map_test.cpp
    arduino/estop_test.cpp
    arduino/hbridge_motor_test.cpp
    arduino/ir_receiver_test.cpp
    arduino/line_sensors_test.cpp
    arduino/pin_map_test.cpp
    arduino/range_sensor_test.cpp
    arduino/status_lamp_test.cpp
    arduino/supply_monitor_test.cpp
    arduino/telemetry_test.cpp
)
target_link_libraries(vnelab_cpp_tests PRIVATE vnelab_arduino vnelab_core GTest::gtest_main)
set_target_properties(vnelab_cpp_tests PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED ON)
target_compile_options(vnelab_cpp_tests PRIVATE -Wall -Wextra -Werror)

include(GoogleTest)
gtest_discover_tests(vnelab_cpp_tests)
