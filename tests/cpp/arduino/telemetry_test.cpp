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

#include "arduino/telemetry.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

class TelemetryLineTest : public ::testing::Test {
   protected:
    fake::StringPrint out_;
};

TEST_F(TelemetryLineTest, WritesLabelColonValueSeparatedByCommas) {
    TelemetryLine line(out_);

    line.add(F("t"), 12340L).add(F("st"), 0L);
    line.end();

    EXPECT_EQ(out_.text, "t:12340,st:0\r\n");
}

TEST_F(TelemetryLineTest, FloatsUseTheGivenDecimals) {
    TelemetryLine line(out_);

    line.add(F("v"), 2.5f, 2).add(F("avg"), 511.6f, 1);
    line.end();

    EXPECT_EQ(out_.text, "v:2.50,avg:511.6\r\n");
}

TEST_F(TelemetryLineTest, NegativeNumbersKeepTheirSign) {
    TelemetryLine line(out_);

    line.add(F("err_us"), -36L);
    line.end();

    EXPECT_EQ(out_.text, "err_us:-36\r\n");
}

}  // namespace lab
}  // namespace vne
