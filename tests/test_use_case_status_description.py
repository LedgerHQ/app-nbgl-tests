import pytest
from application_client.nbgl_command_sender import P1, Errors, NBGLCommandSender
from ragger.backend.interface import BackendInterface
from ragger.navigator import Navigator, NavInsID


@pytest.mark.parametrize("variant", ["success", "failure"])
def test_status_description(
    backend: BackendInterface,
    navigator: Navigator,
    test_name: str,
    default_screenshot_path: str,
    variant: str,
) -> None:
    client = NBGLCommandSender(backend)
    p1 = P1.P1_STATUS_SUCCESS if variant == "success" else P1.P1_STATUS_FAILURE

    with client.test_status_description(p1):
        pass
    # The status screen is dismissed by its timer
    navigator.navigate_and_compare(default_screenshot_path, f"{test_name}_{variant}", [NavInsID.WAIT_FOR_HOME_SCREEN])

    assert client.get_async_response().status == Errors.SW_SUCCESS
