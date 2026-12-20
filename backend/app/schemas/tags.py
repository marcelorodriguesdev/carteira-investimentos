from enum import StrEnum

from app.schemas.common import Input, Output, text


class TagColor(StrEnum):
    BLUE = "blue"
    ORANGE = "orange"
    PURPLE = "purple"
    GREEN = "green"
    PINK = "pink"
    TEAL = "teal"
    RED = "red"
    GRAY = "gray"
    YELLOW = "yellow"


class NewTag(Input):
    name: text(40)
    color: TagColor | None = None  # without a color, uses the least used one


class TagUpdate(Input):
    name: text(40)
    color: TagColor


class TagOut(Output):
    id: int
    name: str
    color: str


class TagWithUsage(TagOut):
    asset_count: int
