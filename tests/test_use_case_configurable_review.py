from pathlib import Path
from typing import Any

import pytest
from application_client.nbgl_command_sender import CLA, Errors, InsType, NBGLCommandSender
from application_client.review_config import MAX_PAIRS, Mode, Operation, ReviewConfig, Warn
from pairwise import pairwise
from ragger.backend.interface import BackendInterface
from ragger.error import ExceptionRAPDU
from ragger.navigator import Navigator
from review_walker import Decision, ReviewWalker, has_initial_warning, is_refused_on_nano

PARAMETERS: dict[str, list[Any]] = {
    "mode": list(Mode),
    "operation": list(Operation),
    "warnings": [
        Warn.NONE,
        Warn.ISSUE,
        Warn.RISK,
        Warn.THREAT,
        Warn.NO_THREAT,
        Warn.BLIND,
        Warn.GATED,
        Warn.ISSUE | Warn.BLIND,
        Warn.RISK | Warn.BLIND,
        Warn.THREAT | Warn.BLIND,
        Warn.NO_THREAT | Warn.BLIND,
    ],
    "skippable": [False, True],
    "tip_box": [False, True],
    "provider": [False, True],
    "subtitle": [False, True],
    "finish_title": [False, True],
    "nb_pairs": [1, 5, MAX_PAIRS],
    "decision": list(Decision),
}


def is_valid(params: dict[str, Any]) -> bool:
    """Reject the combinations that the API can't express."""
    if params["mode"] == Mode.LIGHT and params["warnings"]:
        return False
    if params["mode"] != Mode.REVIEW and params["tip_box"]:
        return False
    # The provider is only used with warnings
    if params["provider"] and not params["warnings"]:
        return False
    # On Nano devices, the skip page is displayed from the second field
    if params["decision"] == Decision.SKIP and not (params["skippable"] and params["nb_pairs"] > 1):
        return False
    config = ReviewConfig(**{name: value for name, value in params.items() if name != "decision"})
    return params["decision"] != Decision.SAFETY or has_initial_warning(config)


def case_id(params: dict[str, Any]) -> str:
    options = [name for name in ("skippable", "tip_box", "provider", "subtitle", "finish_title") if params[name]]
    warnings = [warning.name.lower() for warning in Warn if warning and warning in params["warnings"]]
    names = [params["mode"].name.lower(), params["operation"].name.lower(), *warnings, *options]
    return "-".join([*names, str(params["nb_pairs"]), params["decision"].value])


# Cases whose screens are also compared with snapshots
SNAPSHOT_CASES = {
    "message": (ReviewConfig(operation=Operation.MESSAGE), Decision.SIGN),
    "operation_refused": (ReviewConfig(operation=Operation.OPERATION), Decision.REJECT),
    "address_book_light": (ReviewConfig(Mode.LIGHT, Operation.ADDRESS_BOOK), Decision.SIGN),
    "tip_box": (ReviewConfig(tip_box=True, subtitle=True), Decision.SIGN),
    "skipped": (ReviewConfig(skippable=True, nb_pairs=5), Decision.SKIP),
    "issue": (ReviewConfig(warnings=Warn.ISSUE), Decision.SIGN),
    "issue_blind": (ReviewConfig(warnings=Warn.ISSUE | Warn.BLIND), Decision.SIGN),
    "no_threat_blind": (ReviewConfig(warnings=Warn.NO_THREAT | Warn.BLIND), Decision.SIGN),
    "risk_blind": (ReviewConfig(warnings=Warn.RISK | Warn.BLIND, provider=True), Decision.SIGN),
    "threat_blind": (ReviewConfig(warnings=Warn.THREAT | Warn.BLIND, provider=True), Decision.SIGN),
    "threat_unknown_provider": (ReviewConfig(warnings=Warn.THREAT), Decision.SIGN),
    "gated": (ReviewConfig(warnings=Warn.GATED), Decision.SIGN),
    "gated_streaming": (ReviewConfig(Mode.STREAMING, warnings=Warn.GATED, finish_title=True), Decision.SIGN),
}


def nano_sdk_issue(config: ReviewConfig, decision: Decision) -> str | None:
    """Return the known SDK issue met by a review on Nano devices, if any."""
    if is_refused_on_nano(config):
        return None
    if decision == Decision.SAFETY:
        if config.mode == Mode.REVIEW and config.operation != Operation.TRANSACTION:
            return "The initial warning always proposes to reject a transaction"
        return None
    if (
        config.mode == Mode.STREAMING
        and config.warnings not in (Warn.NONE, Warn.NO_THREAT)
        and not config.finish_title
        and not config.operation.address_book
    ):
        return "The default finish title of a streaming review doesn't mention the accepted risk"
    return None


def run_review(
    backend: BackendInterface,
    navigator: Navigator,
    config: ReviewConfig,
    decision: Decision,
    path: Path | None = None,
    test_name: str | None = None,
) -> None:
    client = NBGLCommandSender(backend)
    walker = ReviewWalker(backend, navigator, config, path, test_name)
    refused = backend.device.is_nano and is_refused_on_nano(config)

    if refused or decision in (Decision.REJECT, Decision.SAFETY):
        with pytest.raises(ExceptionRAPDU) as e:
            with client.test_configurable_review(config):
                walker.walk(decision)
        assert e.value.status == Errors.SW_DENY
    else:
        with client.test_configurable_review(config):
            walker.walk(decision)
        assert client.get_async_response().status == Errors.SW_SUCCESS


@pytest.mark.parametrize("params", [pytest.param(p, id=case_id(p)) for p in pairwise(PARAMETERS, is_valid)])
def test_configurable_review(
    request: pytest.FixtureRequest, backend: BackendInterface, navigator: Navigator, params: dict[str, Any]
) -> None:
    config = ReviewConfig(**{name: value for name, value in params.items() if name != "decision"})
    issue = nano_sdk_issue(config, params["decision"]) if backend.device.is_nano else None
    if issue:
        request.applymarker(pytest.mark.xfail(reason=issue, raises=AssertionError))
    run_review(backend, navigator, config, params["decision"])


@pytest.mark.parametrize("case", SNAPSHOT_CASES)
def test_configurable_review_screens(
    backend: BackendInterface,
    navigator: Navigator,
    test_name: str,
    default_screenshot_path: Path,
    case: str,
) -> None:
    config, decision = SNAPSHOT_CASES[case]
    if backend.device.is_nano and is_refused_on_nano(config):
        pytest.skip("Not supported on Nano devices")
    run_review(backend, navigator, config, decision, default_screenshot_path, f"{test_name}_{case}")


@pytest.mark.parametrize(
    "data",
    [
        pytest.param("", id="empty"),
        pytest.param("0000000000", id="too_short"),
        pytest.param("00000000000100", id="too_long"),
        pytest.param("030000000001", id="mode"),
        pytest.param("000300000001", id="operation"),
        pytest.param("000004000001", id="flags"),
        pytest.param("000000400001", id="warnings"),
        pytest.param("000000004001", id="options"),
        pytest.param("000000000000", id="no_pair"),
        pytest.param("00000000000d", id="too_many_pairs"),
    ],
)
def test_configurable_review_wrong_data(backend: BackendInterface, data: str) -> None:
    with pytest.raises(ExceptionRAPDU) as e:
        backend.exchange(CLA, InsType.TEST_USE_CASE_CONFIGURABLE_REVIEW, data=bytes.fromhex(data))
    assert e.value.status == Errors.SW_INCORRECT_DATA
