from gen.messages_pb2 import DicomFile
from nodes.flag_phi_tags import flag_phi_tags
from nodes._test_fixtures import DicomTestContext, build_ct_fixture, NOT_DICOM_BYTES


def test_flag_phi_tags_detects_known_phi():
    ax = DicomTestContext()
    result = flag_phi_tags(ax, DicomFile(data=build_ct_fixture(include_phi=True)))
    assert result.error == ""
    assert result.contains_phi is True
    by_tag = {t.tag: t for t in result.phi_tags}
    assert by_tag["0010,0010"].keyword == "PatientName"
    assert by_tag["0010,0010"].value == "Test^Patient"
    assert by_tag["0010,0010"].category == "patient_identity"
    assert by_tag["0010,0010"].action == "blank"
    assert by_tag["0020,000D"].category == "uid"
    assert by_tag["0020,000D"].action == "replace_uid"
    assert by_tag["0008,0090"].keyword == "ReferringPhysicianName"
    # PatientSex is intentionally NOT part of the confidentiality profile.
    assert "0010,0040" not in by_tag


def test_flag_phi_tags_no_phi_present():
    ax = DicomTestContext()
    result = flag_phi_tags(ax, DicomFile(data=build_ct_fixture(include_phi=False)))
    # UIDs are always present and always flagged (category "uid"), so
    # contains_phi is still true, but no patient/physician/institution tags.
    categories = {t.category for t in result.phi_tags}
    assert "patient_identity" not in categories
    assert "physician" not in categories


def test_flag_phi_tags_malformed_returns_error():
    ax = DicomTestContext()
    result = flag_phi_tags(ax, DicomFile(data=NOT_DICOM_BYTES))
    assert result.error != ""
    assert len(result.phi_tags) == 0
