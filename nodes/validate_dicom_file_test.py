from gen.messages_pb2 import DicomFile
from nodes.validate_dicom_file import validate_dicom_file
from nodes._test_fixtures import (
    DicomTestContext,
    build_ct_fixture,
    build_missing_required_fixture,
    NOT_DICOM_BYTES,
)


def test_validate_dicom_file_valid_bare_dataset():
    ax = DicomTestContext()
    result = validate_dicom_file(ax, DicomFile(data=build_ct_fixture()))
    assert result.is_valid is True
    assert list(result.errors) == []
    assert list(result.missing_required_tags) == []
    # Our fixtures are meta-less (no 128-byte preamble + "DICM"), so this
    # should be correctly detected as such.
    assert result.has_preamble is False
    assert result.has_dicm_magic is False


def test_validate_dicom_file_missing_required_tags():
    ax = DicomTestContext()
    result = validate_dicom_file(ax, DicomFile(data=build_missing_required_fixture()))
    assert result.is_valid is False
    assert "StudyInstanceUID" not in "".join(result.errors)  # parse succeeded, not a parse error
    joined = " ".join(result.missing_required_tags)
    assert "StudyInstanceUID" in joined
    assert "SeriesInstanceUID" in joined


def test_validate_dicom_file_with_real_preamble_and_magic():
    ax = DicomTestContext()
    data = b"\x00" * 128 + b"DICM" + build_ct_fixture()
    result = validate_dicom_file(ax, DicomFile(data=data))
    assert result.has_preamble is True
    assert result.has_dicm_magic is True
    assert result.is_valid is True


def test_validate_dicom_file_not_dicom():
    ax = DicomTestContext()
    result = validate_dicom_file(ax, DicomFile(data=NOT_DICOM_BYTES))
    assert result.is_valid is False
    assert len(result.errors) > 0
