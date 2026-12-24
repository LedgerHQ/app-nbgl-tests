from collections.abc import Generator
from contextlib import contextmanager
from enum import IntEnum

from ragger.backend.interface import RAPDU, BackendInterface

from application_client.review_config import ReviewConfig

MAX_APDU_LEN: int = 255

CLA: int = 0xE0


class P1(IntEnum):
    # Parameter 1 for screen confirmation for GET_PUBLIC_KEY.
    P1_CONFIRM = 0x01
    # Parameter 1 for Keypad.
    P1_DIGITS = 0x00
    P1_PIN = 0x01
    # Parameter 1 for advanced streaming review Web3 Checks warning.
    P1_W3C_NO_THREAT = 0x00
    P1_W3C_THREAT_DETECTED = 0x01
    # Parameter 1 for keyboard.
    P1_KEYBOARD_BUTTON = 0x00
    P1_KEYBOARD_SUGGESTIONS = 0x01
    # Parameter 1 for advanced choice.
    P1_CHOICE_CENTERED_DETAILS = 0x00
    P1_CHOICE_BAR_LIST_DETAILS = 0x01
    P1_CHOICE_NO_DETAILS = 0x02
    # Parameter 1 for status with description.
    P1_STATUS_SUCCESS = 0x00
    P1_STATUS_FAILURE = 0x01


class P2(IntEnum):
    # Parameter 2 for last APDU to receive.
    P2_LAST = 0x00
    # Parameter 2 for more APDU to receive.
    P2_MORE = 0x80


class InsType(IntEnum):
    GET_VERSION = 0x03
    GET_APP_NAME = 0x04
    TEST_USE_CASE_REVIEW = 0x05
    TEST_USE_CASE_REVIEW_BLIND_SIGNING = 0x06
    TEST_USE_CASE_STREAMING_REVIEW = 0x07
    TEST_USE_CASE_STREAMING_REVIEW_BLIND_SIGNING = 0x08
    TEST_USE_CASE_ADDRESS_REVIEW = 0x09
    TEST_SPINNER = 0x0A
    TEST_USE_CASE_STATIC_REVIEW = 0x0B
    TEST_USE_CASE_LIGHT_REVIEW = 0x0C
    TEST_USE_CASE_CONFIRM = 0x0D
    TEST_USE_CASE_GENERIC_CONFIG = 0x0E
    TEST_USE_CASE_GENERIC_REVIEW = 0x0F
    TEST_USE_CASE_GENERIC_SETTINGS = 0x10
    TEST_USE_CASE_KEYPAD = 0x11
    TEST_USE_CASE_NAVIGATION = 0x12
    TEST_USE_CASE_REVIEW_WARNING = 0x14
    TEST_USE_CASE_ACTION = 0x15
    TEST_USE_CASE_CHOICE_DETAILS = 0x16
    TEST_USE_CASE_REVIEW_MULTIPLE_WARNING = 0x17
    TEST_USE_CASE_ADVANCED_STREAMING_REVIEW = 0x18
    TEST_USE_CASE_KEYBOARD = 0x19
    TEST_USE_CASE_SKIPPABLE_STREAMING_REVIEW = 0x1A
    TEST_USE_CASE_ADVANCED_CHOICE = 0x1B
    TEST_USE_CASE_GENERIC_REVIEW_TITLE = 0x1C
    TEST_USE_CASE_STATUS_DESCRIPTION = 0x1D
    TEST_USE_CASE_CONFIGURABLE_REVIEW = 0x1E


class Errors(IntEnum):
    SW_DENY = 0x6985
    SW_INCORRECT_DATA = 0x6A80
    SW_WRONG_P1P2 = 0x6A86
    SW_WRONG_DATA_LENGTH = 0x6A87
    SW_INS_NOT_SUPPORTED = 0x6D00
    SW_CLA_NOT_SUPPORTED = 0x6E00
    SW_SUCCESS = 0x9000


def split_message(message: bytes, max_size: int) -> list[bytes]:
    return [message[x : x + max_size] for x in range(0, len(message), max_size)]


class NBGLCommandSender:
    def __init__(self, backend: BackendInterface) -> None:
        self.backend = backend

    def get_app_and_version(self) -> RAPDU:
        return self.backend.exchange(
            cla=0xB0,  # specific CLA for BOLOS
            ins=0x01,  # specific INS for get_app_and_version
            p2=P2.P2_LAST,
        )

    def get_version(self) -> RAPDU:
        return self.backend.exchange(cla=CLA, ins=InsType.GET_VERSION, p2=P2.P2_LAST)

    def get_app_name(self) -> RAPDU:
        return self.backend.exchange(cla=CLA, ins=InsType.GET_APP_NAME, p2=P2.P2_LAST)

    @contextmanager
    def test_spinner(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_SPINNER, p2=P2.P2_LAST) as response:
            yield response

    @contextmanager
    def test_generic_settings(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_GENERIC_SETTINGS) as response:
            yield response

    @contextmanager
    def test_generic_config(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_GENERIC_CONFIG) as response:
            yield response

    @contextmanager
    def test_generic_review(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_GENERIC_REVIEW) as response:
            yield response

    @contextmanager
    def test_confirm(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_CONFIRM) as response:
            yield response

    @contextmanager
    def test_keypad(self, p1: int) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_KEYPAD, p1=p1) as response:
            yield response

    @contextmanager
    def test_navigation(self, p1: int) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_NAVIGATION, p1=p1) as response:
            yield response

    @contextmanager
    def test_use_case_review(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_REVIEW, p2=P2.P2_LAST) as response:
            yield response

    @contextmanager
    def test_use_case_blind_signed_review(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_REVIEW_BLIND_SIGNING, p2=P2.P2_LAST) as response:
            yield response

    @contextmanager
    def test_use_case_review_with_warning(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_REVIEW_WARNING) as response:
            yield response

    @contextmanager
    def test_use_case_review_multiple_warnings(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_REVIEW_MULTIPLE_WARNING) as response:
            yield response

    @contextmanager
    def test_use_case_streaming_review(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_STREAMING_REVIEW, p2=P2.P2_LAST) as response:
            yield response

    @contextmanager
    def test_use_case_blind_signed_streaming_review(
        self,
    ) -> Generator[None, None, None]:
        with self.backend.exchange_async(
            cla=CLA,
            ins=InsType.TEST_USE_CASE_STREAMING_REVIEW_BLIND_SIGNING,
            p2=P2.P2_LAST,
        ) as response:
            yield response

    @contextmanager
    def test_use_case_advanced_streaming_review(self, threat: bool) -> Generator[None, None, None]:
        p1 = P1.P1_W3C_THREAT_DETECTED if threat else P1.P1_W3C_NO_THREAT
        with self.backend.exchange_async(
            cla=CLA,
            ins=InsType.TEST_USE_CASE_ADVANCED_STREAMING_REVIEW,
            p1=p1,
            p2=P2.P2_LAST,
        ) as response:
            yield response

    @contextmanager
    def test_use_case_address_review(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_ADDRESS_REVIEW, p2=P2.P2_LAST) as response:
            yield response

    @contextmanager
    def test_use_case_long_address_review(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_ADDRESS_REVIEW, p1=0x01, p2=P2.P2_LAST) as response:
            yield response

    @contextmanager
    def test_use_case_long_address_review_with_tags(
        self,
    ) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_ADDRESS_REVIEW, p1=0x02, p2=P2.P2_LAST) as response:
            yield response

    @contextmanager
    def test_use_case_static_review(self, p1: int) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_STATIC_REVIEW, p1=p1, p2=P2.P2_LAST) as response:
            yield response

    @contextmanager
    def test_use_case_light_review(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_LIGHT_REVIEW, p2=P2.P2_LAST) as response:
            yield response

    def get_async_response(self) -> RAPDU | None:
        return self.backend.last_async_response

    @contextmanager
    def test_action(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_ACTION) as response:
            yield response

    @contextmanager
    def test_choice_details(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_CHOICE_DETAILS) as response:
            yield response

    @contextmanager
    def test_keyboard(self, p1: int) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_KEYBOARD, p1=p1) as response:
            yield response

    @contextmanager
    def test_skippable_streaming_review(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_SKIPPABLE_STREAMING_REVIEW) as response:
            yield response

    @contextmanager
    def test_advanced_choice(self, p1: int) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_ADVANCED_CHOICE, p1=p1) as response:
            yield response

    @contextmanager
    def test_generic_review_title(self) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_GENERIC_REVIEW_TITLE) as response:
            yield response

    @contextmanager
    def test_status_description(self, p1: int) -> Generator[None, None, None]:
        with self.backend.exchange_async(cla=CLA, ins=InsType.TEST_USE_CASE_STATUS_DESCRIPTION, p1=p1) as response:
            yield response

    @contextmanager
    def test_configurable_review(self, config: ReviewConfig) -> Generator[None, None, None]:
        with self.backend.exchange_async(
            cla=CLA, ins=InsType.TEST_USE_CASE_CONFIGURABLE_REVIEW, data=config.serialize()
        ) as response:
            yield response
