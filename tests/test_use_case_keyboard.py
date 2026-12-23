import pytest
from application_client.nbgl_command_sender import P1, Errors, NBGLCommandSender
from ledgered.devices import DeviceType
from ragger.backend.interface import BackendInterface
from ragger.error import ExceptionRAPDU
from ragger.navigator import Navigator, NavIns, NavInsID

# "Confirm" button, above the keyboard
CONFIRM_BUTTON = {DeviceType.STAX: (200, 355), DeviceType.FLEX: (240, 328), DeviceType.APEX_P: (150, 210)}


@pytest.mark.parametrize("variant", ["button", "suggestions"])
def test_keyboard(
    backend: BackendInterface,
    navigator: Navigator,
    test_name: str,
    default_screenshot_path: str,
    variant: str,
) -> None:
    client = NBGLCommandSender(backend)

    if variant == "button":
        p1, expected = P1.P1_KEYBOARD_BUTTON, b"ab"
        if backend.device.is_nano:
            pytest.skip("Nano keyboards have no validation key, see test_keyboard_erase")
        else:
            instructions = [
                # One letter per instruction, to wait for each screen update
                NavIns(NavInsID.KB_LETTER_ONLY_WRITE, ("a",)),
                NavIns(NavInsID.KB_LETTER_ONLY_WRITE, ("b",)),
                NavIns(NavInsID.TOUCH, CONFIRM_BUTTON[backend.device.type]),
            ]
    else:
        # Words starting with 'z' are "zebra", "zero" and "zone"
        p1, expected = P1.P1_KEYBOARD_SUGGESTIONS, b"zero"
        if backend.device.is_nano:
            instructions = [
                NavInsID.LEFT_CLICK,
                NavInsID.LEFT_CLICK,
                NavInsID.BOTH_CLICK,
                NavInsID.RIGHT_CLICK,
                NavInsID.BOTH_CLICK,
            ]
        else:
            if backend.device.type == DeviceType.APEX_P:
                # Second suggestion of the single row
                select = NavIns(NavInsID.TOUCH, (220, 190))
            else:
                select = NavIns(NavInsID.SUGGESTION_CHOOSE, (2,))
            instructions = [NavIns(NavInsID.KB_LETTER_ONLY_WRITE, ("z",)), select]

    with client.test_keyboard(p1):
        navigator.navigate_and_compare(default_screenshot_path, f"{test_name}_{variant}", instructions)

    response = client.get_async_response()
    assert response.status == Errors.SW_SUCCESS
    assert response.data == expected


def test_keyboard_erase(
    backend: BackendInterface,
    navigator: Navigator,
    test_name: str,
    default_screenshot_path: str,
) -> None:
    client = NBGLCommandSender(backend)

    if not backend.device.is_nano:
        pytest.skip("Touch devices are covered by test_keyboard")
    # Type "ab", erase it, then leave with backspace on the empty entry
    erase = [NavInsID.LEFT_CLICK, NavInsID.BOTH_CLICK]
    instructions = [NavInsID.BOTH_CLICK, NavInsID.RIGHT_CLICK, NavInsID.BOTH_CLICK] + erase * 3

    with pytest.raises(ExceptionRAPDU) as e:
        with client.test_keyboard(P1.P1_KEYBOARD_BUTTON):
            navigator.navigate_and_compare(default_screenshot_path, test_name, instructions)

    assert e.value.status == Errors.SW_DENY
