from dataclasses import dataclass
from enum import Enum, IntEnum, IntFlag

MAX_PAIRS = 12


class Mode(IntEnum):
    REVIEW = 0
    LIGHT = 1
    STREAMING = 2


class Operation(Enum):
    """Operation wording, type and address book flag."""

    TRANSACTION = ("transaction", 0, False)
    MESSAGE = ("message", 1, False)
    OPERATION = ("operation", 2, False)
    ADDRESS_BOOK = ("operation", 2, True)

    def __init__(self, noun: str, op_type: int, address_book: bool) -> None:
        self.noun = noun
        self.op_type = op_type
        self.address_book = address_book


class Warn(IntFlag):
    """Pre-defined warnings, in sync with nbgl_warningType_t."""

    NONE = 0
    ISSUE = 1 << 0
    RISK = 1 << 1
    THREAT = 1 << 2
    NO_THREAT = 1 << 3
    BLIND = 1 << 4
    GATED = 1 << 5


@dataclass(frozen=True)
class ReviewConfig:
    """Parameters of the configurable review, see doc/APDU.md."""

    mode: Mode = Mode.REVIEW
    operation: Operation = Operation.TRANSACTION
    warnings: Warn = Warn.NONE
    skippable: bool = False
    tip_box: bool = False
    provider: bool = False
    subtitle: bool = False
    finish_title: bool = False
    nb_pairs: int = 2

    def serialize(self) -> bytes:
        flags = self.skippable << 0 | self.operation.address_book << 1
        # The provider option gathers its name, the URL and the message
        options = self.tip_box << 0 | (0b111 if self.provider else 0) << 1 | self.subtitle << 4 | self.finish_title << 5
        return bytes([self.mode, self.operation.op_type, flags, self.warnings, options, self.nb_pairs])
