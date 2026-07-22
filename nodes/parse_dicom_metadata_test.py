from gen.messages_pb2 import DicomFile
from nodes.parse_dicom_metadata import parse_dicom_metadata
from nodes._test_fixtures import DicomTestContext, build_ct_fixture, NOT_DICOM_BYTES


def test_parse_dicom_metadata_known_values():
    # Independent oracle: build_ct_fixture hand-encodes DICOM bytes with a
    # raw struct-based writer (no pydicom involved in constructing the
    # fixture) -- these are the ground-truth values the node must recover.
    ax = DicomTestContext()
    result = parse_dicom_metadata(ax, DicomFile(data=build_ct_fixture()))
    assert result.error == ""
    assert result.sop_class_uid == "1.2.840.10008.5.1.4.1.1.7"
    assert result.sop_instance_uid == "1.2.3.4.5.6.7.8.9.0"
    assert result.study_instance_uid == "1.2.3.4.100"
    assert result.series_instance_uid == "1.2.3.4.200"
    assert result.modality == "CT"
    assert result.patient_id == "TESTID001"
    assert result.manufacturer == "Acme Scanners Inc"
    assert result.is_implicit_vr is True
    assert result.is_little_endian is True

    by_tag = {e.tag: e for e in result.elements}
    assert by_tag["0010,0010"].keyword == "PatientName"
    assert by_tag["0010,0010"].value == "Test^Patient"
    assert by_tag["0010,0010"].vr == "PN"
    assert by_tag["0010,0010"].is_private is False
    assert by_tag["0028,0010"].value == "512"  # Rows


def test_parse_dicom_metadata_private_tag_flagged():
    ax = DicomTestContext()
    from nodes._test_fixtures import _elem  # noqa: reuse the raw encoder

    buf = build_ct_fixture() + _elem(0x0009, 0x0001, b"private-value")
    result = parse_dicom_metadata(ax, DicomFile(data=buf))
    by_tag = {e.tag: e for e in result.elements}
    assert by_tag["0009,0001"].is_private is True


def test_parse_dicom_metadata_malformed_returns_error_not_crash():
    ax = DicomTestContext()
    result = parse_dicom_metadata(ax, DicomFile(data=NOT_DICOM_BYTES))
    assert result.error != ""
    assert len(result.elements) == 0


def test_parse_dicom_metadata_empty_input_returns_error():
    ax = DicomTestContext()
    result = parse_dicom_metadata(ax, DicomFile(data=b""))
    assert result.error != ""
