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

// The car's keys: what each button of the ELEGOO remote and each key of the Serial Monitor asks for. This is data
// about this car and this remote, so it lives beside the sketch; the mode machine in the library never sees a key.
// A remote that sends other codes is fixed here, with the ir_receiver example to read them.
//
//   command                     remote button           Serial key
//   stop: idle, motors released OK, 0                   x, 0, space
//   drive while held            up, down, left, right   w, s, a, d
//   manual: free <-> guarded    9                       9
//   manual speed level          * slower, # faster      - slower, + faster
//   line follow                 1                       1
//   obstacle avoid              2                       2
//   test scenarios 1 to 5       3 to 7                  3 to 7
//
// The ELEGOO remote sends NEC address 0x00. The remote's command bytes are the standard NEC ones, which are the
// kit's 32-bit values with the third byte's bits reversed (the kit's up arrow 0x00FF629D is command 0x46).

#include <vnelab.h>

namespace remote_keys {

using vne::lab::CarCommand;

constexpr uint8_t kIrAddress = 0x00;  // A code from another remote, say a TV's, is ignored.

struct Key {
    CarCommand command;
    uint8_t script;  // The script number from 1 for eScript, else 0.
};

inline Key fromIr(uint8_t command) {
    switch (command) {
        case 0x46:
            return {CarCommand::eForward, 0};
        case 0x15:
            return {CarCommand::eBack, 0};
        case 0x44:
            return {CarCommand::eLeft, 0};
        case 0x43:
            return {CarCommand::eRight, 0};
        case 0x40:  // OK
        case 0x52:  // 0
            return {CarCommand::eStop, 0};
        case 0x5A:  // 9
            return {CarCommand::eToggleGuard, 0};
        case 0x16:  // 1
            return {CarCommand::eLine, 0};
        case 0x19:  // 2
            return {CarCommand::eAvoid, 0};
        case 0x42:  // *
            return {CarCommand::eSlower, 0};
        case 0x4A:  // #
            return {CarCommand::eFaster, 0};
        case 0x0D:  // 3
            return {CarCommand::eScript, 1};
        case 0x0C:  // 4
            return {CarCommand::eScript, 2};
        case 0x18:  // 5
            return {CarCommand::eScript, 3};
        case 0x5E:  // 6
            return {CarCommand::eScript, 4};
        case 0x08:  // 7
            return {CarCommand::eScript, 5};
        default:
            return {CarCommand::eNone, 0};
    }
}

inline Key fromSerial(int key) {
    switch (key) {
        case 'w':
            return {CarCommand::eForward, 0};
        case 's':
            return {CarCommand::eBack, 0};
        case 'a':
            return {CarCommand::eLeft, 0};
        case 'd':
            return {CarCommand::eRight, 0};
        case 'x':
        case '0':
        case ' ':
            return {CarCommand::eStop, 0};
        case '9':
            return {CarCommand::eToggleGuard, 0};
        case '1':
            return {CarCommand::eLine, 0};
        case '2':
            return {CarCommand::eAvoid, 0};
        case '-':
            return {CarCommand::eSlower, 0};
        case '+':
            return {CarCommand::eFaster, 0};
        case '3':
        case '4':
        case '5':
        case '6':
        case '7':
            return {CarCommand::eScript, static_cast<uint8_t>(key - '3' + 1)};
        case '\r':
        case '\n':
            return {CarCommand::eNone, 0};  // The monitor's line ending.
        default:
            return {CarCommand::eStop, 0};  // Any other key stops the car: unknown input never keeps it moving.
    }
}

}  // namespace remote_keys
