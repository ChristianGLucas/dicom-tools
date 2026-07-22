from gen.messages_pb2 import TagQuery
from nodes.lookup_dicom_tag import lookup_dicom_tag
from nodes._test_fixtures import DicomTestContext


def test_lookup_dicom_tag_by_keyword():
    ax = DicomTestContext()
    result = lookup_dicom_tag(ax, TagQuery(tag_or_keyword="PatientName"))
    assert result.found is True
    assert result.tag == "0010,0010"
    assert result.vr == "PN"
    assert result.name == "Patient's Name"
    assert result.is_retired is False


def test_lookup_dicom_tag_by_tag_string_variants():
    ax = DicomTestContext()
    for variant in ["0008,0018", "(0008,0018)", "0008, 0018"]:
        result = lookup_dicom_tag(ax, TagQuery(tag_or_keyword=variant))
        assert result.found is True, variant
        assert result.keyword == "SOPInstanceUID"
        assert result.vr == "UI"


def test_lookup_dicom_tag_retired_attribute():
    # RecognitionCode (0008,0010) was retired from the DICOM standard --
    # a well-known, independently-verifiable fact about PS3.6, not derived
    # from this package's own code.
    ax = DicomTestContext()
    result = lookup_dicom_tag(ax, TagQuery(tag_or_keyword="0008,0010"))
    assert result.found is True
    assert result.keyword == "RecognitionCode"
    assert result.is_retired is True


def test_lookup_dicom_tag_unknown_returns_not_found():
    ax = DicomTestContext()
    result = lookup_dicom_tag(ax, TagQuery(tag_or_keyword="NotARealKeyword"))
    assert result.found is False


def test_lookup_dicom_tag_empty_input_returns_not_found():
    ax = DicomTestContext()
    result = lookup_dicom_tag(ax, TagQuery(tag_or_keyword=""))
    assert result.found is False
