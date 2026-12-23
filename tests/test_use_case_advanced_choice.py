import pytest
from application_client.nbgl_command_sender import P1, Errors, NBGLCommandSender
from ragger.backend.interface import BackendInterface
from ragger.error import ExceptionRAPDU
from ragger.navigator import Navigator, NavInsID

VARIANTS = {
    "centered_details": P1.P1_CHOICE_CENTERED_DETAILS,
    "bar_list_details": P1.P1_CHOICE_BAR_LIST_DETAILS,
    "no_details": P1.P1_CHOICE_NO_DETAILS,
}


@pytest.mark.parametrize("variant", VARIANTS)
def test_advanced_choice(
    backend: BackendInterface,
    navigator: Navigator,
    test_name: str,
    default_screenshot_path: str,
    variant: str,
) -> None:
    client = NBGLCommandSender(backend)

    if backend.device.is_nano:
        # Three intro pages, one page per bar, then confirm
        nb_pages = 5 if variant == "bar_list_details" else 3
        instructions = [NavInsID.RIGHT_CLICK] * nb_pages + [NavInsID.BOTH_CLICK]
    else:
        instructions = [NavInsID.USE_CASE_CHOICE_CONFIRM]
        if variant != "no_details":
            # Open the details from the header icon, then go back
            instructions = [NavInsID.RIGHT_HEADER_TAP, NavInsID.LEFT_HEADER_TAP, *instructions]

    with client.test_advanced_choice(VARIANTS[variant]):
        navigator.navigate_and_compare(default_screenshot_path, f"{test_name}_{variant}", instructions)

    assert client.get_async_response().status == Errors.SW_SUCCESS


def test_advanced_choice_refused(
    backend: BackendInterface,
    navigator: Navigator,
    test_name: str,
    default_screenshot_path: str,
) -> None:
    client = NBGLCommandSender(backend)

    if backend.device.is_nano:
        instructions = [NavInsID.RIGHT_CLICK] * 4 + [NavInsID.BOTH_CLICK]
    else:
        instructions = [NavInsID.USE_CASE_CHOICE_REJECT]

    with pytest.raises(ExceptionRAPDU) as e:
        with client.test_advanced_choice(P1.P1_CHOICE_NO_DETAILS):
            navigator.navigate_and_compare(default_screenshot_path, test_name, instructions)

    assert e.value.status == Errors.SW_DENY
