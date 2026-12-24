from enum import Enum
from pathlib import Path
from time import sleep, time

from application_client.review_config import Mode, ReviewConfig, Warn
from ledgered.devices import DeviceType
from ragger.backend.interface import BackendInterface
from ragger.error import ExceptionRAPDU
from ragger.navigator import Navigator, NavIns, NavInsID

SKIP_BUTTON = {DeviceType.STAX: (340, 40), DeviceType.FLEX: (420, 45), DeviceType.APEX_P: (260, 30)}

TITLE = "Review title"
SUBTITLE = "Review subtitle"
FINISH_TITLE = "Custom finish title"
TIP_BOX = "Custom tip-box"
PROVIDER = "Checker"
PROVIDER_MESSAGE = "Message from the provider."
NANO_SKIP_PAGE = "press both to skip"

# Title and description of each warning in the security report
REPORT = {
    Warn.ISSUE: ("Transaction Check unavailable", None),
    Warn.RISK: ("Risk detected", "This transaction was scanned as risky by Web3 Checks."),
    Warn.THREAT: ("Critical threat", "This transaction was scanned as malicious by Web3 Checks."),
    Warn.NO_THREAT: ("No threat detected", "Transaction Check didn't find any threat"),
    Warn.BLIND: ("Blind signing required", "This transaction's details are not fully verifiable."),
}


class Decision(Enum):
    SIGN = "sign"
    REJECT = "reject"
    SKIP = "skip"  # Skip the fields, then sign
    SAFETY = "safety"  # Leave from the initial warning


def shown_warnings(config: ReviewConfig) -> Warn:
    """Gated signing is always displayed as a blind signing."""
    return config.warnings | Warn.BLIND if Warn.GATED in config.warnings else config.warnings


def has_initial_warning(config: ReviewConfig) -> bool:
    return bool(shown_warnings(config) & (Warn.RISK | Warn.THREAT | Warn.BLIND))


def is_refused_on_nano(config: ReviewConfig) -> bool:
    """Nano devices only support a risk or a threat alongside a blind signing."""
    warnings = shown_warnings(config)
    return bool(warnings & (Warn.RISK | Warn.THREAT)) and Warn.BLIND not in warnings


def tip_box_text(config: ReviewConfig) -> str | None:
    """Return the tip-box text on touch devices, warnings having the priority over the custom one."""
    warnings = shown_warnings(config)
    blind = Warn.BLIND in warnings
    suffix = " Blind signing required." if blind else ""
    if Warn.ISSUE in warnings:
        return "Transaction Check unavailable" + ("." + suffix if blind else "")
    if Warn.THREAT in warnings:
        return "Critical threat detected." + suffix
    if Warn.RISK in warnings:
        return "Potential risk detected." + suffix
    if Warn.NO_THREAT in warnings:
        return "No threat detected by Transaction Check" + (" but blind signing required." if blind else ".")
    if blind:
        return "Blind signing required."
    return TIP_BOX if config.tip_box else None


class ReviewWalker:
    """Walk through a configurable review, checking the texts displayed on each screen.

    Each screen is also compared with its snapshot when a path is provided.
    """

    def __init__(
        self,
        backend: BackendInterface,
        navigator: Navigator,
        config: ReviewConfig,
        path: Path | None = None,
        test_name: str | None = None,
    ) -> None:
        self.backend = backend
        self.navigator = navigator
        self.config = config
        self.path = path
        self.test_name = test_name
        self.is_nano = backend.device.is_nano
        self.nb_steps = 0

    def walk(self, decision: Decision) -> None:
        """Review everything, up to the status screen. Raise ExceptionRAPDU when it is refused."""
        if self.is_nano and is_refused_on_nano(self.config):
            self._finish(None, accepted=False)
        self.navigator.navigate_and_compare(self.path, self.test_name, [])
        if has_initial_warning(self.config):
            self._initial_warning(decision)
        if self.is_nano:
            self._nano_review(decision)
        else:
            self._touch_review(decision)

    def _text(self) -> str:
        events = self.backend.get_current_screen_content()["events"]
        return " ".join(" ".join(event["text"] for event in events).split())

    def _expect(self, *texts: str | None) -> str:
        """Wait for all the given texts on the screen, and return its whole text."""
        expected = [text for text in texts if text is not None]
        end = time() + 3
        while True:
            screen = self._text()
            missing = [text for text in expected if text not in screen]
            if not missing:
                return screen
            assert time() < end, f"{missing} not found in {screen!r}"
            sleep(0.05)

    def _step(self, instruction: NavIns | NavInsID) -> None:
        self.navigator.navigate_and_compare(
            self.path,
            self.test_name,
            [instruction],
            screen_change_before_first_instruction=False,
            snap_start_idx=self.nb_steps,
        )
        self.nb_steps += 1

    def _finish(self, instruction: NavIns | NavInsID | None, accepted: bool) -> None:
        """Run the last instruction, and check the status screen."""
        status = f"{self.config.operation.noun.capitalize()} {'signed' if accepted else 'rejected'}"
        try:
            if instruction is None:
                self.navigator.navigate([])
            else:
                self._step(instruction)
        except ExceptionRAPDU:
            self._expect(status)
            raise
        self._expect(status)

    def _initial_warning(self, decision: Decision) -> None:
        warnings = shown_warnings(self.config)
        if self.is_nano:
            self._expect("Blind signing ahead", "To accept risk, press both buttons")
            if decision == Decision.SAFETY:
                self._step(NavInsID.RIGHT_CLICK)
                self._expect(self._reject_text())
                self._finish(NavInsID.BOTH_CLICK, accepted=False)
            self._step(NavInsID.BOTH_CLICK)
            return

        provider = PROVIDER if self.config.provider else "[unknown]"
        message = PROVIDER_MESSAGE if self.config.provider else None
        if Warn.THREAT in warnings:
            self._expect("Critical threat", f"Detected by {provider}", message or "Unidentified threat")
            self._expect("Accept threat and continue")
        elif Warn.RISK in warnings:
            self._expect("Potential risk", f"Detected by {provider}", message or "Unidentified risk")
            self._expect("Accept risk and continue")
        elif Warn.GATED in warnings:
            self._expect("Blind signing ahead", "Explore safer alternatives", "Accept risk and continue")
        else:
            self._expect("Blind signing ahead", "not fully verifiable", "Continue anyway")
        self._expect("Back to safety")
        if decision == Decision.SAFETY:
            self._finish(NavInsID.USE_CASE_CHOICE_CONFIRM, accepted=False)
        self._step(NavInsID.USE_CASE_CHOICE_REJECT)

    def _check_field(self, screen: str, first: int) -> int:
        """Check that the screen displays consecutive fields, and return the index of the next one."""
        index = first
        while f"Field {index:02}" in screen:
            assert f"Value {index:02}" in screen
            index += 1
        assert index > first, f"Field {first:02} not found in {screen!r}"
        return index

    def _reject_text(self) -> str:
        if self.config.operation.address_book:
            return "Cancel"
        return f"Reject {self.config.operation.noun}" if self.is_nano else "Reject"

    def _finish_text(self) -> str:
        if self.config.finish_title:
            # Streaming reviews ignore the finish title of an address book operation on Nano
            if not (self.is_nano and self.config.operation.address_book and self.config.mode == Mode.STREAMING):
                return FINISH_TITLE
        if self.is_nano and self.config.operation.address_book:
            return "Confirm contact details"
        if self.is_nano and shown_warnings(self.config) not in (Warn.NONE, Warn.NO_THREAT):
            return f"Accept risk and sign {self.config.operation.noun}"
        return f"Sign {self.config.operation.noun}"

    def _security_report(self) -> None:
        """Open the security report and each of its details from the first page, then come back."""
        self._step(NavInsID.INFO_HEADER_TAP)
        self._expect("Security report")
        for warning, (title, description) in REPORT.items():
            if warning in shown_warnings(self.config):
                if self.config.provider and warning in (Warn.RISK, Warn.THREAT):
                    description = PROVIDER_MESSAGE
                self._expect(title, description)
            else:
                assert title not in self._text()
        for warning in REPORT:
            # The absence of threat has no details
            if warning in shown_warnings(self.config) and warning != Warn.NO_THREAT:
                self._report_details(warning)
        self._step(NavInsID.LEFT_HEADER_TAP)
        self._expect(TITLE)

    def _report_details(self, warning: Warn) -> None:
        events = self.backend.get_current_screen_content()["events"]
        bar = next(event for event in events if REPORT[warning][0].startswith(event["text"]))
        self._step(NavIns(NavInsID.TOUCH, (bar["x"] + bar["w"] // 2, bar["y"] + bar["h"] // 2)))
        if warning == Warn.BLIND:
            self._expect("This transaction cannot be Clear Signed")
        elif warning == Warn.ISSUE:
            self._expect("Transaction Check unavailable", "Get help at ledger.com/e11")
        elif self.config.provider:
            self._expect(f"{PROVIDER} report", "Scan to view full report")
        else:
            self._expect("[unknown] report")
        self._step(NavInsID.LEFT_HEADER_TAP)
        self._expect("Security report")

    def _touch_review(self, decision: Decision) -> None:
        config = self.config
        tip_box = tip_box_text(config)
        screen = self._expect(TITLE, SUBTITLE if config.subtitle else None, tip_box or "Swipe to review", self._reject_text())
        assert (SUBTITLE in screen) == config.subtitle
        assert ("Swipe to review" in screen) == (tip_box is None)
        if config.warnings:
            self._security_report()

        self._step(NavInsID.SWIPE_CENTER_TO_LEFT)
        index = 1
        while index <= config.nb_pairs:
            screen = self._expect(f"Field {index:02}", self._reject_text())
            assert ("Skip" in screen) == config.skippable
            index = self._check_field(screen, index)
            if decision == Decision.SKIP:
                self._step(NavIns(NavInsID.TOUCH, SKIP_BUTTON[self.backend.device.type]))
                self._expect("Skip review?", "Yes, skip", "Go back to review")
                self._step(NavInsID.USE_CASE_CHOICE_CONFIRM)
                break
            self._step(NavInsID.SWIPE_CENTER_TO_LEFT)

        if config.mode == Mode.LIGHT:
            button = "Confirm" if config.operation.address_book else "Approve"
            confirm = NavInsID.USE_CASE_CHOICE_CONFIRM
        else:
            button = "Hold to sign"
            confirm = NavInsID.USE_CASE_REVIEW_CONFIRM
        self._expect(self._finish_text(), button, self._reject_text())
        if decision == Decision.REJECT:
            self._step(NavInsID.USE_CASE_REVIEW_REJECT)
            self._expect(f"Reject {config.operation.noun}?", "Yes, reject", f"Go back to {config.operation.noun}")
            self._finish(NavInsID.USE_CASE_CHOICE_CONFIRM, accepted=False)
        self._finish(confirm, accepted=True)

    def _nano_review(self, decision: Decision) -> None:
        config = self.config
        self._expect(TITLE)
        if config.subtitle:
            self._step(NavInsID.RIGHT_CLICK)
            self._expect(SUBTITLE)

        self._step(NavInsID.RIGHT_CLICK)
        for index in range(1, config.nb_pairs + 1):
            # The skip page precedes each field, except the first one
            if config.skippable and index > 1:
                self._expect(NANO_SKIP_PAGE)
                if decision == Decision.SKIP:
                    self._step(NavInsID.BOTH_CLICK)
                    break
                self._step(NavInsID.RIGHT_CLICK)
            self._expect(f"Field {index:02}", f"Value {index:02}")
            self._step(NavInsID.RIGHT_CLICK)

        self._expect(self._finish_text())
        if decision == Decision.REJECT:
            self._step(NavInsID.RIGHT_CLICK)
            self._expect(self._reject_text())
            self._finish(NavInsID.BOTH_CLICK, accepted=False)
        self._finish(NavInsID.BOTH_CLICK, accepted=True)
