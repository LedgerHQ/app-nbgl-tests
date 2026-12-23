/*****************************************************************************
 *   Ledger App NBGL_Tests.
 *   (c) 2020 Ledger SAS.
 *
 *  Licensed under the Apache License, Version 2.0 (the "License");
 *  you may not use this file except in compliance with the License.
 *  You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 *
 *  Unless required by applicable law or agreed to in writing, software
 *  distributed under the License is distributed on an "AS IS" BASIS,
 *  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 *  See the License for the specific language governing permissions and
 *  limitations under the License.
 *****************************************************************************/

#include "nbgl_use_case.h"
#include "os.h"
#include "os_utils.h"
#include "glyphs.h"
#include "io.h"
#include "display.h"
#include "menu.h"
#include "status_words.h"
#include "types.h"

// The header icon is only used on touch devices.
#ifdef SCREEN_SIZE_WALLET
#define DETAILS_ICON (&SEARCH_ICON)
#else
#define DETAILS_ICON NULL
#endif

static void choice_cb(bool confirm) {
    io_send_sw(confirm ? SWO_SUCCESS : SWO_CONDITIONS_NOT_SATISFIED);
    ui_menu_main();
}

int ui_display_advanced_choice(uint8_t variant) {
    static const char *const texts[] = {"Unknown recipient", "Unlimited approval"};
    static const char *const subTexts[] = {"First transfer to it", "All tokens can be spent"};
    static nbgl_warningDetails_t details;

    if (variant > P1_CHOICE_NO_DETAILS) {
        return io_send_sw(SWO_INCORRECT_P1_P2);
    }
    explicit_bzero(&details, sizeof(details));
    details.title = "Risk details";
    if (variant == P1_CHOICE_BAR_LIST_DETAILS) {
        details.type = BAR_LIST_WARNING;
        details.barList.nbBars = ARRAYLEN(texts);
        details.barList.texts = texts;
        details.barList.subTexts = subTexts;
    } else {
        details.type = CENTERED_INFO_WARNING;
        details.centeredInfo.icon = &WARNING_ICON;
        details.centeredInfo.title = "Risk details";
        details.centeredInfo.description = "This operation may drain your account.";
    }

    nbgl_useCaseAdvancedChoiceWithDetails(&WARNING_ICON,
                                          (variant == P1_CHOICE_NO_DETAILS) ? NULL : DETAILS_ICON,
                                          "Risky operation",
                                          "Do you want to continue?",
                                          "Check the details first",
                                          "Continue",
                                          "Back to safety",
                                          (variant == P1_CHOICE_NO_DETAILS) ? NULL : &details,
                                          choice_cb);
    return 0;
}
