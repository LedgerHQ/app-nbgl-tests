from application_client.nbgl_command_sender import Errors, NBGLCommandSender
from ledgered.devices import DeviceType
from ragger.backend.interface import BackendInterface
from ragger.navigator import Navigator, NavIns, NavInsID

SKIP_BUTTON = {DeviceType.STAX: (340, 40), DeviceType.FLEX: (420, 45), DeviceType.APEX_P: (260, 30)}


def test_skippable_streaming_review_skipped(
    backend: BackendInterface,
    navigator: Navigator,
    test_name: str,
    default_screenshot_path: str,
) -> None:
    client = NBGLCommandSender(backend)

    if backend.device.is_nano:
        # Skip from the "skip" page, then sign
        instructions = [NavInsID.RIGHT_CLICK] * 3 + [NavInsID.BOTH_CLICK] * 2
    else:
        instructions = [
            NavInsID.SWIPE_CENTER_TO_LEFT,
            NavInsID.SWIPE_CENTER_TO_LEFT,
            NavIns(NavInsID.TOUCH, SKIP_BUTTON[backend.device.type]),
            NavInsID.USE_CASE_CHOICE_CONFIRM,
            NavInsID.USE_CASE_REVIEW_CONFIRM,
        ]

    with client.test_skippable_streaming_review():
        navigator.navigate_and_compare(default_screenshot_path, test_name, instructions)

    assert client.get_async_response().status == Errors.SW_SUCCESS
