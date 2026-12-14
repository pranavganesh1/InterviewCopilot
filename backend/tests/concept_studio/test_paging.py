import pytest

from app.concept_studio.simulations.paging import run_lab, translate, worked_example

pytestmark = pytest.mark.pure


def test_worked_example_is_page_3_frame_7():
    result = worked_example()
    assert result["fault"] is False
    assert result["page"] == 3
    assert result["offset"] == 0x25
    assert result["frame"] == 7
    assert result["physical"] == 0x0725
    assert result["table_frames"] == [0, 1]


def test_missing_page_faults():
    result = translate(0x0500, 8, {3: (7, True)})
    assert result["page"] == 5
    assert result["fault"] is True
    assert result["physical"] is None
    assert result["fault_kind"] == "unmapped"


def test_invalid_bit_faults():
    result = translate(0x0410, 8, {4: (2, False)})
    assert result["page"] == 4
    assert result["offset"] == 0x10
    assert result["fault"] is True
    assert result["fault_kind"] == "invalid"


def test_lab_matches_the_worked_numbers_and_separates_faults():
    hit = run_lab(0x0325, 256, 7, True, True)
    assert hit["kind"] == "hit"
    assert hit["page"] == 3
    assert hit["offset"] == 37
    assert hit["physical"] == 1829
    missing = run_lab(0x0325, 256, 7, False, True)
    assert missing["kind"] == "not-resident"
    assert missing["physical"] is None
    denied = run_lab(0x0325, 256, 7, True, False)
    assert denied["kind"] == "forbidden"
    wide = run_lab(0x0325, 4096, 7, True, True)
    assert wide["page"] == 0
    assert wide["offset"] == 805
