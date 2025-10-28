from dataclasses import dataclass
from typing import Tuple, Dict


@dataclass
class Element:
    name: str
    offset: Tuple[float, float]


ELEMENTS: Dict[str, Element] = {
    "login_btn": Element(name="login_btn", offset=(-75.000, 666.000)),
}
