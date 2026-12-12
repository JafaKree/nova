import pytest

from nova.face import NullFace
from nova.face.cards import ClockCard


def test_null_face_accepts_known_names_and_cards():
    face = NullFace()
    face.show("happy")
    face.react("nod")
    face.card(ClockCard())
    face.card(None)
    face.close()


@pytest.mark.parametrize("call", ["show", "react"])
def test_null_face_rejects_unknown_names(call):
    with pytest.raises(ValueError):
        getattr(NullFace(), call)("moonwalk")
