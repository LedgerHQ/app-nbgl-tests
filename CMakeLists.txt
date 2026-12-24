# ****************************************************************************
#    Ledger App NBGL_Tests
#    (c) 2023 Ledger SAS.
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.
# ****************************************************************************

# The minimum CMake version is set by the SDK presets (CMakePresets.json)
cmake_minimum_required(VERSION ${LEDGER_CMAKE_MINIMUM_VERSION})

# Application version
project(app-nbgl-tests VERSION 1.2.0 LANGUAGES C)

include($ENV{BOLOS_SDK}/cmake/LedgerApp.cmake)

# Application variant, selected with -DCOIN=<variant>
set(COIN nbgl_test CACHE STRING "Application variant")

# APP_TYPE selects the home screen: APP_DEMO_TYPE and APP_NBGL_TYPE are both 1
if(COIN STREQUAL "demo")
    set(APPNAME "Ledger Demo")
    set(APP_TYPE 1)
    set(ICON_STAX icons/app_demo_32px.png)
    set(ICON_FLEX icons/app_demo_40px.png)
    set(ICON_APEX_P icons/app_demo_32px_apex.png)
else()
    set(APPNAME "NBGL Tests")
    set(APP_TYPE 0)
    set(ICON_STAX icons/app_nbgl_tests_32px.png)
    set(ICON_FLEX icons/app_nbgl_tests_40px.png)
    set(ICON_APEX_P icons/app_nbgl_tests_32px_apex.png)
endif()

# Fixed initial letter on Nano keyboards, for stable snapshots (read by the SDK)
add_compile_definitions(KEYBOARD_NOT_SHUFFLED)

ledger_app(
    # Application name
    NAME        "${APPNAME}"

    # Settings "Developer" line, and copyright holder ("(c) <year>" is prepended)
    AUTHOR      "Ledger"
    COPYRIGHT   "Ledger SAS"

    # Application variants
    VARIANT_PARAM COIN
    VARIANTS      nbgl_test demo

    # Application icons
    ICON_NANOX  icons/app_nbgl_tests_14px.png
    ICON_NANOS2 icons/app_nbgl_tests_14px.png
    ICON_STAX   ${ICON_STAX}
    ICON_FLEX   ${ICON_FLEX}
    ICON_APEX_P ${ICON_APEX_P}

    # Home Screen icon of the Nano devices, generated from the App icon
    ICON_HOME_NANO glyphs/home_nbgl_tests_14px.gif

    # Application glyphs
    GLYPHS_DIR  glyphs

    # Application allowed derivation curves and paths
    CURVES      secp256k1
    PATHS       "44'/1'"

    FEATURES
        BLUETOOTH
        NBGL_QRCODE
        NBGL_KEYPAD
        NBGL_KEYBOARD
)

target_compile_definitions(app PRIVATE
    APP_DEMO_TYPE
    APP_NBGL_TYPE
    APP_TYPE=${APP_TYPE}
)
