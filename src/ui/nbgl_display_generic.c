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

static void reject_cb(void) {
    io_send_sw(SWO_CONDITIONS_NOT_SATISFIED);
    ui_menu_main();
}

static void confirm_cb(int token, uint8_t index, int page) {
    UNUSED(index);
    UNUSED(page);

    if (token == FIRST_USER_TOKEN) {
        io_send_sw(SWO_SUCCESS);
        ui_menu_main();
    }
}

int ui_display_generic_review_title(void) {
    static nbgl_contentTagValue_t pairs[4];
    static nbgl_content_t contentsList[2];
    static nbgl_genericContents_t contents;

    explicit_bzero(pairs, sizeof(pairs));
    pairs[0].item = "Operation";
    pairs[0].value = "Register account";
    pairs[1].item = "Account name";
    pairs[1].value = "Savings";
    pairs[2].item = "Address";
    pairs[2].value = "0x519192a437e6aeb895Cec72828A73B11b698dE3a";
    pairs[3].item = "Network";
    pairs[3].value = "NBT testnet";
    pairs[3].forcePageStart = 1;

    explicit_bzero(contentsList, sizeof(contentsList));
    contentsList[0].type = TAG_VALUE_LIST;
    contentsList[0].content.tagValueList.pairs = pairs;
    contentsList[0].content.tagValueList.nbPairs = ARRAYLEN(pairs);
#ifdef SCREEN_SIZE_WALLET
    contentsList[1].type = INFO_LONG_PRESS;
    contentsList[1].content.infoLongPress.text = "Confirm the registration";
    contentsList[1].content.infoLongPress.icon = &ICON_APP;
    contentsList[1].content.infoLongPress.longPressText = "Hold to confirm";
    contentsList[1].content.infoLongPress.longPressToken = FIRST_USER_TOKEN;
#else
    // Nano devices have no long press content
    contentsList[1].type = INFO_BUTTON;
    contentsList[1].content.infoButton.text = "Confirm the registration";
    contentsList[1].content.infoButton.icon = &ICON_APP;
    contentsList[1].content.infoButton.buttonText = "Confirm";
    contentsList[1].content.infoButton.buttonToken = FIRST_USER_TOKEN;
#endif
    contentsList[1].contentActionCallback = confirm_cb;

    contents.callbackCallNeeded = false;
    contents.contentsList = contentsList;
    contents.nbContents = ARRAYLEN(contentsList);

    nbgl_useCaseGenericReviewWithTitle(&contents, "Account registration", "Cancel", reject_cb);
    return 0;
}
