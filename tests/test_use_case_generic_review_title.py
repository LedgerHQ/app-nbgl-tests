from application_client.nbgl_command_sender import Errors, NBGLCommandSender
from ragger.backend.interface import BackendInterface
from ragger.navigator import Navigator, NavInsID


def test_generic_review_title(
    backend: BackendInterface,
    navigator: Navigator,
    test_name: str,
    default_screenshot_path: str,
) -> None:
    client = NBGLCommandSender(backend)

    if backend.device.is_nano:
        navigate, validate, text = NavInsID.RIGHT_CLICK, [NavInsID.BOTH_CLICK], "Confirm"
    else:
        navigate, validate, text = NavInsID.SWIPE_CENTER_TO_LEFT, [NavInsID.USE_CASE_REVIEW_CONFIRM], "Hold to confirm"

    with client.test_generic_review_title():
        navigator.navigate_until_text_and_compare(navigate, validate, text, default_screenshot_path, test_name)

    assert client.get_async_response().status == Errors.SW_SUCCESS
