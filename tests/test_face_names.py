import pytest

from nova.face.names import check_name


def test_known_name_passes():
    check_name("idle", {"idle": 1})


def test_unknown_name_raises():
    with pytest.raises(ValueError):
        check_name("moonwalk", {"idle": 1})
