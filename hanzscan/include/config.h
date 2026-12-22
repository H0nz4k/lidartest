#pragma once
// Create config_local.h and override these macros after the commissioning checklist.
#if __has_include("config_local.h")
#include "config_local.h"
#endif
#ifndef SCAN_LIDAR_MODEL
#define SCAN_LIDAR_MODEL 1  // 1 = 360 S9 (default), 0 = ETA Raggio
#endif
#ifndef SCAN_MOTION_ENABLED
#define SCAN_MOTION_ENABLED 0
#endif
#ifndef SCAN_AP_PASSWORD
#define SCAN_AP_PASSWORD "HanzScan-Bench"
#endif
#ifndef SCAN_STEPS_PER_REV
#define SCAN_STEPS_PER_REV 3200L  // US-17HS4023 candidate: 200 full steps x 16 microsteps, direct drive; verify
#endif
#ifndef SCAN_ARC_DEG
#define SCAN_ARC_DEG 180
#endif
#ifndef SCAN_INCREMENT_DEG
#define SCAN_INCREMENT_DEG 2
#endif
#ifndef SCAN_DIR_HIGH
#define SCAN_DIR_HIGH 1
#endif
#ifndef SCAN_THETA_SIGN
#define SCAN_THETA_SIGN 1
#endif
#ifndef SCAN_THETA_ZERO_DEG
#define SCAN_THETA_ZERO_DEG 0.0f
#endif
#ifndef SCAN_PIVOT_RADIAL_M
#define SCAN_PIVOT_RADIAL_M 0.0f
#endif
#ifndef SCAN_PIVOT_TANGENTIAL_M
#define SCAN_PIVOT_TANGENTIAL_M 0.0f
#endif
#ifndef SCAN_PIVOT_VERTICAL_M
#define SCAN_PIVOT_VERTICAL_M 0.0f
#endif
#ifndef SCAN_MPU_ENABLED
#define SCAN_MPU_ENABLED 0
#endif
#ifndef SCAN_PANEL_BUTTON_ENABLED
#define SCAN_PANEL_BUTTON_ENABLED 1
#endif
#ifndef SCAN_RGB_ENABLED
#define SCAN_RGB_ENABLED 1
#endif
// Standard XIAO ESP32-S3 (not Sense SD/camera expansion).
constexpr int PIN_STEP = 1;      // D0
constexpr int PIN_DIR = 2;       // D1
constexpr int PIN_ENABLE = 4;    // D3, active LOW, external 10k pull-up
constexpr int PIN_LIMIT_LOW = 7; // D8, NC to GND
constexpr int PIN_LIMIT_HIGH = 8;// D9, NC to GND
constexpr int PIN_BUTTON = 9;   // D10, NO momentary switch to GND; pull-up
constexpr int PIN_RGB = 43;     // D6, WS2812B data via 5V level shifter; UART0 TX not used
constexpr int PIN_RX = 44;       // D7, verified LiDAR TX via appropriate level conversion
constexpr int PIN_SDA = 5;       // D4
constexpr int PIN_SCL = 6;       // D5
constexpr unsigned STEP_INTERVAL_US = 3000;
constexpr unsigned SETTLE_MS = 350;
constexpr unsigned CAPTURE_TIMEOUT_MS = 3000;
constexpr unsigned CLIENT_TIMEOUT_MS = 8000;
constexpr unsigned LIDAR_BAUD = 115200;
static_assert(SCAN_LIDAR_MODEL == 0 || SCAN_LIDAR_MODEL == 1, "Select ETA (0) or S9 (1)");
static_assert(SCAN_STEPS_PER_REV >= 200 && SCAN_STEPS_PER_REV <= 100000, "Calibrate steps per output turn");
static_assert(SCAN_ARC_DEG > 0 && SCAN_ARC_DEG <= 180, "Travel must be within 180 degrees");
static_assert(SCAN_INCREMENT_DEG > 0 && SCAN_INCREMENT_DEG <= SCAN_ARC_DEG && SCAN_INCREMENT_DEG <= 10, "Invalid increment");
static_assert(SCAN_THETA_SIGN == 1 || SCAN_THETA_SIGN == -1, "Invalid theta sign");
static_assert(sizeof(SCAN_AP_PASSWORD) >= 9 && sizeof(SCAN_AP_PASSWORD) <= 64, "WPA2 password 8-63 chars");
