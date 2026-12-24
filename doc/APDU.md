# Application Protocol Data Unit (APDU)

The communication protocol used by [BOLOS](https://ledger.readthedocs.io/en/latest/bolos/overview.html)
to exchange [APDU](https://en.wikipedia.org/wiki/Smart_card_application_protocol_data_unit)
is very close to [ISO 7816-4](https://www.iso.org/standard/77180.html) with a few differences:

- `Lc` length is always exactly 1 byte
- No `Le` field in APDU command
- Maximum size of APDU command is 260 bytes: 5 bytes of header + 255 bytes of data
- Maximum size of APDU response is 260 bytes: 258 bytes of response data + 2 bytes of status word

Status words tend to be similar to common [APDU responses](https://www.eftlab.com/knowledge-base/complete-list-of-apdu-responses/)
in the industry.

## Command APDU

| Field name | Length (bytes) | Description |
| --- | --- | --- |
| CLA | 1 | Instruction class - indicates the type of command |
| INS | 1 | Instruction code - indicates the specific command |
| P1 | 1 | Instruction parameter 1 for the command |
| P2 | 1 | Instruction parameter 2 for the command |
| Lc | 1 | The number of bytes of command data to follow (a value from 0 to 255) |
| CData | var | Command data with `Lc` bytes |

## Response APDU

| Field name | Length (bytes) | Description |
| --- | --- | --- |
| RData | var | Response data (can be empty) |
| SW | 2 | Status word containing command processing status (e.g. `0x9000` for success) |

## Configurable review

`INS` `0x1E` starts a review whose parameters are given in `CData`, with `P1` and `P2` set to 0.
All the fields are mandatory and 1 byte long:

| Field | Values |
| --- | --- |
| Mode | `0`: review, `1`: light review, `2`: streaming review |
| Operation type | `0`: transaction, `1`: message, `2`: operation |
| Flags | bit 0: skippable, bit 1: address book |
| Warnings | bitfield of `nbgl_warningType_t`, from bit 0 (`W3C_ISSUE_WARN`) to bit 5 (`GATED_SIGNING_WARN`) |
| Options | bit 0: tip-box, bit 1: report provider, bit 2: report URL, bit 3: provider message, bit 4: subtitle, bit 5: finish title |
| Number of pairs | from 1 to 12 |

The tip-box is only used by the review mode, and the light review ignores the warnings.

| SW | Description |
| --- | --- |
| `0x9000` | Review accepted |
| `0x6985` | Review rejected |
| `0x6A80` | Invalid parameters |
