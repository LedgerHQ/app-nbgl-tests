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

#include <stdbool.h>  // bool
#include <string.h>   // memset

#include "os.h"
#include "glyphs.h"
#include "os_io_seproxyhal.h"
#include "nbgl_use_case.h"
#include "io.h"
#include "bip32.h"
#include "format.h"

#include "display.h"
#include "constants.h"
#include "globals.h"
#include "status_words.h"
#include "validate.h"
#include "menu.h"

#define PAIRS_NB 5

// Buffer where the transaction amount string is written
static char g_amount[30];
// Buffer where the transaction address string is written
static char g_address[43];
static char g_address_long[100];

static nbgl_contentTagValue_t pairs[PAIRS_NB];
static nbgl_contentTagValueList_t pairList;
static nbgl_warning_t warning = {0};
static nbgl_preludeDetails_t prelude_details = {0};
static nbgl_genericDetails_t generic_details = {0};

// called when long press button on 3rd page is long-touched or when reject footer is touched
static void review_choice(bool confirm) {
    // Answer, display a status page and go back to main
    validate_transaction(confirm);
    if (confirm) {
        nbgl_useCaseReviewStatus(STATUS_TYPE_TRANSACTION_SIGNED, ui_menu_main);
    } else {
        nbgl_useCaseReviewStatus(STATUS_TYPE_TRANSACTION_REJECTED, ui_menu_main);
    }
}

// Public function to start the transaction review
// - Check if the app is in the right state for transaction review
// - Format the amount and address strings in g_amount and g_address buffers
// - Display the first screen of the transaction review
// - Display a warning if the transaction is blind-signed
int ui_display_review(bool is_blind_signed) {
    // Format amount and address to g_amount and g_address buffers
    memset(g_amount, 0, sizeof(g_amount));
    snprintf(g_amount, sizeof(g_amount), "NBT 0.99");
    memset(g_address, 0, sizeof(g_address));
    snprintf(g_address, sizeof(g_address), "0x1234567890");

    // Setup data to display
    pairs[0].item = "Amount";
    pairs[0].value = g_amount;
    pairs[1].item = "Address";
    pairs[1].value = g_address;

    // Setup list
    pairList.nbMaxLinesForValue = 0;
    pairList.nbPairs = 2;
    pairList.pairs = pairs;

    if (is_blind_signed) {
        // Start blind-signing review flow
        nbgl_useCaseReviewBlindSigning(TYPE_TRANSACTION,
                                       &pairList,
                                       &ICON_APP,
                                       "Review transaction\nto send NBT",
                                       NULL,
#ifdef SCREEN_SIZE_WALLET
                                       "Sign transaction\nto send NBT",
#else
                                       NULL,
#endif
                                       NULL,
                                       review_choice);
    } else {
        // Start review flow
        nbgl_useCaseReview(TYPE_TRANSACTION,
                           &pairList,
                           &ICON_APP,
                           "Review transaction\nto send NBT",
                           NULL,
#ifdef SCREEN_SIZE_WALLET
                           "Sign transaction\nto send NBT",
#else
                           NULL,
#endif
                           review_choice);
    }

    return 0;
}

// used to simulate several streamed APDUs
static uint8_t streaming_counter;
static char buffer[10];
static bool more_data_to_send() {
    memset(buffer, 0, sizeof(buffer));
    snprintf(buffer, sizeof(buffer), "NBT %u", 10 * streaming_counter);

    // Setup data to display
    pairs[0].item = "Amount";
    pairs[0].value = buffer;
    pairs[1].item = "Address";
    pairs[1].value = "0x1234567890";
    pairs[2].item = "Long text";
    pairs[2].value =
        "Very long text to test the more feature of the screen\n"
        "Very long text to test the more feature of the screen\n"
        "Very long text to test the more feature of the screen\n"
        "Very long text to test the more feature of the screen\n"
        "Very long text to test the more feature of the screen\n"
        "Very long text to test the more feature of the screen\n";

    // Setup list
    pairList.nbMaxLinesForValue = 0;
    // add a 3rd pair with a long text to test the more feature (for the last screen)
    if (streaming_counter == 2) {
        pairList.nbPairs = 3;
    } else {
        pairList.nbPairs = 2;
    }
    pairList.pairs = pairs;
    streaming_counter--;

    // stop streaming when counter is 0 (all APDUs received)
    return streaming_counter > 0;
}

static void onTransactionContinue(bool askMore) {
    if (askMore) {
        if (more_data_to_send()) {
            nbgl_useCaseReviewStreamingContinue(&pairList, onTransactionContinue);
        } else {
#ifdef SCREEN_SIZE_WALLET
            nbgl_useCaseReviewStreamingFinish("Sign transaction\nto send NBT", review_choice);
#else
            nbgl_useCaseReviewStreamingFinish("Sign transaction", review_choice);
#endif
        }
    } else {
        review_choice(false);
    }
}

int ui_display_streaming_review(bool is_blind_signed) {
    // streaming counter initialization
    streaming_counter = 4;

    if (is_blind_signed) {
        // Start streaming blind-signing review flow
        nbgl_useCaseReviewStreamingBlindSigningStart(TYPE_TRANSACTION,
                                                     &ICON_APP,
                                                     "Review transaction\nto send NBT",
                                                     NULL,
                                                     onTransactionContinue);
    } else {
        // Start streaming review flow
        nbgl_useCaseReviewStreamingStart(TYPE_TRANSACTION,
                                         &ICON_APP,
                                         "Review transaction\nto send NBT",
                                         NULL,
                                         onTransactionContinue);
    }

    return 0;
}

int ui_display_advanced_streaming_review(bool is_threat) {
    // streaming counter initialization
    streaming_counter = 4;

    // Setup Web3 Checks warning
    explicit_bzero(&warning, sizeof(nbgl_warning_t));
    warning.predefinedSet = is_threat ? (1 << W3C_THREAT_DETECTED_WARN) : (1 << W3C_NO_THREAT_WARN);
    warning.reportProvider = "Blockaid";
    warning.reportUrl = "url.com/od24xz";
    warning.providerMessage = "Transaction checked by Blockaid.";

    // Start advanced streaming review flow
    nbgl_useCaseAdvancedReviewStreamingStart(TYPE_TRANSACTION,
                                             &ICON_APP,
                                             "Review transaction\nto send NBT",
                                             NULL,
                                             &warning,
                                             onTransactionContinue);

    return 0;
}

static void onSkippableContinue(bool askMore);

static void finish_skippable_review(void) {
#ifdef SCREEN_SIZE_WALLET
    nbgl_useCaseReviewStreamingFinish("Sign transaction\nto send NBT", review_choice);
#else
    nbgl_useCaseReviewStreamingFinish("Sign transaction", review_choice);
#endif
}

static void onSkippableContinue(bool askMore) {
    if (!askMore) {
        review_choice(false);
    } else if (streaming_counter > 0) {
        more_data_to_send();
        nbgl_useCaseReviewStreamingContinueExt(&pairList,
                                               onSkippableContinue,
                                               finish_skippable_review);
    } else {
        finish_skippable_review();
    }
}

int ui_display_skippable_streaming_review(void) {
    streaming_counter = 4;

    nbgl_useCaseReviewStreamingStart(TYPE_TRANSACTION | SKIPPABLE_OPERATION,
                                     &ICON_APP,
                                     "Review transaction\nto send NBT",
                                     "Skippable review",
                                     onSkippableContinue);
    return 0;
}

static void quit_cb(void) {
    io_send_sw(SWO_CONDITIONS_NOT_SATISFIED);
    ui_menu_main();
}

static void control_cb(int token, uint8_t index, int page) {
    UNUSED(index);
    UNUSED(page);

    if (token == FIRST_USER_TOKEN) {
        io_send_sw(SWO_SUCCESS);
    } else {
        io_send_sw(SWO_CONDITIONS_NOT_SATISFIED);
    }
    ui_menu_main();
}

static void content_cb(uint8_t contentIndex, nbgl_content_t *content) {
    memset(content, 0, sizeof(nbgl_content_t));

    switch (contentIndex) {
        case 0:
            content->type = CENTERED_INFO;
            content->content.centeredInfo.text1 = "Centered Info";
            content->content.centeredInfo.text2 = "Text 2";
            content->content.centeredInfo.icon = &ICON_INFO;
            break;
        case 1:
            // Format amount and address to g_amount and g_address buffers
            memset(g_amount, 0, sizeof(g_amount));
            snprintf(g_amount, sizeof(g_amount), "NBT 0.99");
            memset(g_address, 0, sizeof(g_address));
            snprintf(g_address, sizeof(g_address), "0x1234567890");
            memset(g_address_long, 0, sizeof(g_address_long));
            snprintf(g_address_long,
                     sizeof(g_address_long),
                     "5A8FgbMkmG2e3J41sBdjvjaBUyz8qHohsQcGtRf63qEUTMBvmA45fpp5pSacMdSg7A3b71RejLzB8"
                     "EkGbfjp5PELVHCRUaE");
            // Setup data to display
            pairs[0].item = "Amount";
            pairs[0].value = g_amount;
            pairs[1].item = "Address Short";
            pairs[1].value = g_address;
            pairs[2].item = "Address Long";
            pairs[2].value = g_address_long;

            content->type = TAG_VALUE_LIST;
            content->content.tagValueList.nbPairs = 3;
            content->content.tagValueList.pairs = pairs;
            break;
        case 2:
            content->type = INFO_BUTTON;
            content->content.infoButton.text = "Info Button";
            content->content.infoButton.icon = &ICON_APP;
            content->content.infoButton.buttonText = "Valid";
            content->content.infoButton.buttonToken = FIRST_USER_TOKEN;
            content->contentActionCallback = control_cb;
            break;
        default:
            break;
    }
}

int ui_display_generic_review(void) {
    static nbgl_genericContents_t genericContent = {0};

    genericContent.callbackCallNeeded = true;
    genericContent.contentGetterCallback = content_cb;
    genericContent.nbContents = 3;

    // Start review flow
    nbgl_useCaseGenericReview(&genericContent, "Cancel", quit_cb);

    return 0;
}

int ui_display_review_multiple_warnings(void) {
    uint8_t nbPairs = 0;
    // Setup data to display
    explicit_bzero(pairs, sizeof(nbgl_contentTagValue_t) * PAIRS_NB);
    explicit_bzero(&pairList, sizeof(nbgl_contentTagValueList_t));
    pairList.pairs = pairs;

    pairs[nbPairs].item = "From";
    pairs[nbPairs].value = "0x519192a437e6aeb895Cec72828A73B11b698dE3a";
    nbPairs++;
    pairs[nbPairs].item = "Amount";
    pairs[nbPairs].value = "ETH 0";
    nbPairs++;
    pairs[nbPairs].item = "To";
    pairs[nbPairs].value = "0x16D5A408e807db8eF7c578279BEeEe6b228f1c1C";
    nbPairs++;
    pairs[nbPairs].item = "Max fees";
    pairs[nbPairs].value = "ETH 0.0047303";
    nbPairs++;

    // Setup list
    pairList.nbPairs = nbPairs;

    // Setup warning
    explicit_bzero(&warning, sizeof(nbgl_warning_t));
    warning.predefinedSet = (1 << BLIND_SIGNING_WARN);

    generic_details.title = "Discover safer signing";
#ifdef SCREEN_SIZE_WALLET
    generic_details.type = QRCODE_WARNING;
    generic_details.qrCode.url = "ledger.com/tiny-url";
    generic_details.qrCode.text1 = "ledger.com/tiny-url";
    generic_details.qrCode.text2 = "Discover a safer way to sign your transactions";
    generic_details.qrCode.centered = true;
#else
    generic_details.type = CENTERED_INFO_WARNING;
    generic_details.centeredInfo.title = "Center warning";
#endif

#ifdef SCREEN_SIZE_WALLET
    prelude_details.icon = &LARGE_REVIEW_ICON;
#else
    prelude_details.icon = &REVIEW_ICON;
#endif
    prelude_details.title = "There is a safer\nway to sign";
    prelude_details.description = "Introduction message";
    prelude_details.buttonText = "Learn more";
    prelude_details.footerText = "Continue to blind signing";
    prelude_details.details = &generic_details;

    warning.prelude = &prelude_details;

    // Start review flow
    nbgl_useCaseAdvancedReview(TYPE_TRANSACTION,
                               &pairList,
                               &ICON_ETHEREUM,
                               "Review warnings transaction\n(demo)",
                               NULL,
#ifdef SCREEN_SIZE_WALLET
                               "Accept risk and sign\ntransaction? (demo)",
#else
                               "Accept risk and sign transaction",
#endif
                               NULL,
                               &warning,
                               review_choice);

    return 0;
}
