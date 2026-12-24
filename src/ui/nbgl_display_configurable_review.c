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

#include <stdio.h>  // snprintf

#include "nbgl_use_case.h"
#include "os.h"
#include "os_utils.h"
#include "buffer.h"
#include "glyphs.h"
#include "io.h"
#include "display.h"
#include "menu.h"
#include "status_words.h"
#include "validate.h"

// Number of pairs provided at each step of a streaming review
#define PAIRS_PER_STEP 2
#define MAX_PAIRS      12
#define PAIR_TEXT_LEN  sizeof("Field 00")

#define OPTION_TIP_BOX          (1 << 0)
#define OPTION_REPORT_PROVIDER  (1 << 1)
#define OPTION_REPORT_URL       (1 << 2)
#define OPTION_PROVIDER_MESSAGE (1 << 3)
#define OPTION_SUBTITLE         (1 << 4)
#define OPTION_FINISH_TITLE     (1 << 5)
#define OPTIONS_MASK            0x3F

#define FLAG_SKIPPABLE    (1 << 0)
#define FLAG_ADDRESS_BOOK (1 << 1)
#define FLAGS_MASK        0x03

typedef enum {
    MODE_REVIEW = 0,
    MODE_LIGHT,
    MODE_STREAMING,
} review_mode_e;

// APDU payload, see doc/APDU.md
typedef struct {
    uint8_t mode;
    uint8_t op_type;
    uint8_t flags;
    uint8_t warnings;
    uint8_t options;
    uint8_t nb_pairs;
} review_config_t;

static review_config_t config;
static nbgl_warning_t warning;
static nbgl_contentTagValue_t pairs[MAX_PAIRS];
static nbgl_contentTagValueList_t pair_list;
static char items[MAX_PAIRS][PAIR_TEXT_LEN];
static char values[MAX_PAIRS][PAIR_TEXT_LEN];
static uint8_t nb_sent_pairs;

static const char *const TIP_BOX_TYPES[] = {"Tip type"};
static const char *const TIP_BOX_CONTENTS[] = {"Tip content"};

static void review_choice(bool confirm) {
    static const nbgl_reviewStatusType_t SIGNED[] = {
        [TYPE_TRANSACTION] = STATUS_TYPE_TRANSACTION_SIGNED,
        [TYPE_MESSAGE] = STATUS_TYPE_MESSAGE_SIGNED,
        [TYPE_OPERATION] = STATUS_TYPE_OPERATION_SIGNED,
    };
    static const nbgl_reviewStatusType_t REJECTED[] = {
        [TYPE_TRANSACTION] = STATUS_TYPE_TRANSACTION_REJECTED,
        [TYPE_MESSAGE] = STATUS_TYPE_MESSAGE_REJECTED,
        [TYPE_OPERATION] = STATUS_TYPE_OPERATION_REJECTED,
    };

    validate_transaction(confirm);
    nbgl_useCaseReviewStatus(confirm ? SIGNED[config.op_type] : REJECTED[config.op_type],
                             ui_menu_main);
}

static const char *option_text(uint8_t option, const char *text) {
    return (config.options & option) ? text : NULL;
}

static void finish_streaming(void) {
    nbgl_useCaseReviewStreamingFinish(option_text(OPTION_FINISH_TITLE, "Custom finish title"),
                                      review_choice);
}

static void continue_streaming(bool confirm) {
    if (!confirm) {
        review_choice(false);
        return;
    }
    if (nb_sent_pairs >= config.nb_pairs) {
        finish_streaming();
        return;
    }
    pair_list.pairs = &pairs[nb_sent_pairs];
    pair_list.nbPairs = MIN(PAIRS_PER_STEP, config.nb_pairs - nb_sent_pairs);
    nb_sent_pairs += pair_list.nbPairs;
    nbgl_useCaseReviewStreamingContinueExt(
        &pair_list,
        continue_streaming,
        (config.flags & FLAG_SKIPPABLE) ? finish_streaming : NULL);
}

static bool parse_config(uint8_t *data, size_t data_len) {
    buffer_t buf = {.ptr = data, .size = data_len, .offset = 0};

    if (!buffer_read_u8(&buf, &config.mode) || !buffer_read_u8(&buf, &config.op_type) ||
        !buffer_read_u8(&buf, &config.flags) || !buffer_read_u8(&buf, &config.warnings) ||
        !buffer_read_u8(&buf, &config.options) || !buffer_read_u8(&buf, &config.nb_pairs) ||
        buffer_can_read(&buf, 1)) {
        return false;
    }
    return (config.mode <= MODE_STREAMING) && (config.op_type <= TYPE_OPERATION) &&
           ((config.flags & ~FLAGS_MASK) == 0) && (config.warnings < (1 << NB_WARNING_TYPES)) &&
           ((config.options & ~OPTIONS_MASK) == 0) && (config.nb_pairs > 0) &&
           (config.nb_pairs <= MAX_PAIRS);
}

static void prepare_pairs(void) {
    explicit_bzero(pairs, sizeof(pairs));
    explicit_bzero(&pair_list, sizeof(pair_list));
    for (uint8_t i = 0; i < config.nb_pairs; i++) {
        snprintf(items[i], sizeof(items[i]), "Field %02u", i + 1);
        snprintf(values[i], sizeof(values[i]), "Value %02u", i + 1);
        pairs[i].item = items[i];
        pairs[i].value = values[i];
    }
    pair_list.pairs = pairs;
    pair_list.nbPairs = config.nb_pairs;
}

static void prepare_warning(void) {
    explicit_bzero(&warning, sizeof(warning));
    warning.predefinedSet = config.warnings;
    warning.reportProvider = option_text(OPTION_REPORT_PROVIDER, "Checker");
    warning.reportUrl = option_text(OPTION_REPORT_URL, "url.com/od24xz");
    warning.providerMessage = option_text(OPTION_PROVIDER_MESSAGE, "Message from the provider.");
}

int ui_display_configurable_review(uint8_t *data, size_t data_len) {
    static const nbgl_tipBox_t TIP_BOX = {.text = "Custom tip-box",
                                          .modalTitle = "Tip-box details",
                                          .type = INFOS_LIST,
                                          .infos = {.nbInfos = ARRAYLEN(TIP_BOX_TYPES),
                                                    .infoTypes = TIP_BOX_TYPES,
                                                    .infoContents = TIP_BOX_CONTENTS}};
    const char *title = "Review title";
    const char *subtitle;
    const char *finish_title;
    nbgl_operationType_t op_type;

    if (!parse_config(data, data_len)) {
        return io_send_sw(SWO_INCORRECT_DATA);
    }
    prepare_pairs();
    prepare_warning();

    subtitle = option_text(OPTION_SUBTITLE, "Review subtitle");
    finish_title = option_text(OPTION_FINISH_TITLE, "Custom finish title");
    op_type = config.op_type;
    if (config.flags & FLAG_SKIPPABLE) {
        op_type |= SKIPPABLE_OPERATION;
    }
    if (config.flags & FLAG_ADDRESS_BOOK) {
        op_type |= ADDRESS_BOOK_OPERATION;
    }

    switch (config.mode) {
        case MODE_LIGHT:
            nbgl_useCaseReviewLight(op_type,
                                    &pair_list,
                                    &ICON_APP,
                                    title,
                                    subtitle,
                                    finish_title,
                                    review_choice);
            break;
        case MODE_STREAMING:
            nb_sent_pairs = 0;
            nbgl_useCaseAdvancedReviewStreamingStart(op_type,
                                                     &ICON_APP,
                                                     title,
                                                     subtitle,
                                                     &warning,
                                                     continue_streaming);
            break;
        default:
            nbgl_useCaseAdvancedReview(op_type,
                                       &pair_list,
                                       &ICON_APP,
                                       title,
                                       subtitle,
                                       finish_title,
                                       (config.options & OPTION_TIP_BOX) ? &TIP_BOX : NULL,
                                       &warning,
                                       review_choice);
            break;
    }
    return 0;
}
