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

#include <string.h>  // strlen, strncmp

#include "nbgl_use_case.h"
#include "os.h"
#include "os_utils.h"
#include "io.h"
#include "display.h"
#include "menu.h"
#include "status_words.h"
#include "types.h"

#ifdef NBGL_KEYBOARD

#define ENTRY_MAX_LEN 8

static char entry[ENTRY_MAX_LEN + 1];
static const char *suggestions[NB_MAX_SUGGESTION_BUTTONS];

static const char *const WORDS[] = {"abandon",
                                    "ability",
                                    "able",
                                    "about",
                                    "above",
                                    "absent",
                                    "absorb",
                                    "abstract",
                                    "absurd",
                                    "abuse",
                                    "access",
                                    "accident",
                                    "zebra",
                                    "zero",
                                    "zone"};

static void send_text(const char *text) {
    io_send_response_pointer((const uint8_t *) text, strlen(text), SWO_SUCCESS);
    ui_menu_main();
}

static void on_confirm(void) {
    send_text(entry);
}

static void on_back(void) {
    io_send_sw(SWO_CONDITIONS_NOT_SATISFIED);
    ui_menu_main();
}

// Touch devices identify the button by its token, Nano devices by its index.
static void on_suggestion(int token, uint8_t index) {
    send_text(suggestions[token - FIRST_USER_TOKEN + index]);
}

// Propose the words starting with the current entry.
static void update_suggestions(nbgl_layoutKeyboardContent_t *content, uint32_t *mask) {
    size_t len = strlen(entry);
    uint8_t nbMatches = 0;
    uint8_t nbUsed = 0;

    for (size_t i = 0; (len > 0) && (i < ARRAYLEN(WORDS)); i++) {
        const char *word = PIC(WORDS[i]);
        if (strncmp(word, entry, len) == 0) {
            if (nbUsed < NB_MAX_SUGGESTION_BUTTONS) {
                suggestions[nbUsed++] = word;
            }
            nbMatches++;
        }
    }
    content->suggestionButtons.nbUsedButtons = nbUsed;
#ifndef SCREEN_SIZE_WALLET
    content->suggestionButtons.nbCandidates = nbMatches;
#else
    UNUSED(nbMatches);
#endif
    *mask = 0;
}

int ui_display_keyboard(uint8_t variant) {
    static nbgl_keyboardParams_t params;

    if (variant > P1_KEYBOARD_SUGGESTIONS) {
        return io_send_sw(SWO_INCORRECT_P1_P2);
    }
    explicit_bzero(&params, sizeof(params));
    params.entryBuffer = entry;
    params.entryMaxLen = ENTRY_MAX_LEN;
    params.lettersOnly = true;
#ifdef SCREEN_SIZE_WALLET
    params.mode = MODE_LETTERS;
    params.casing = LOWER_CASE;
#else
    params.mode = MODE_LOWER_LETTERS;
#endif

    if (variant == P1_KEYBOARD_BUTTON) {
        params.type = KEYBOARD_WITH_BUTTON;
        params.title = "Enter a name";
#ifdef HAVE_SE_TOUCH
        params.confirmationParams.buttonText = "Confirm";
#endif
        params.confirmationParams.onButtonCallback = on_confirm;
    } else {
        params.type = KEYBOARD_WITH_SUGGESTIONS;
        params.title = "Enter a word";
#ifdef HAVE_SE_TOUCH
        params.numbered = true;
        params.number = 1;
#endif
        params.suggestionParams.buttons = suggestions;
        params.suggestionParams.firstButtonToken = FIRST_USER_TOKEN;
        params.suggestionParams.onButtonCallback = on_suggestion;
        params.suggestionParams.updateButtonsCallback = update_suggestions;
    }
    nbgl_useCaseKeyboard(&params, on_back);
    return 0;
}

#else   // NBGL_KEYBOARD
int ui_display_keyboard(uint8_t variant) {
    UNUSED(variant);
    return io_send_sw(SWO_INVALID_INS);
}
#endif  // NBGL_KEYBOARD
