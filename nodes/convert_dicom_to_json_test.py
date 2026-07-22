import json

from gen.messages_pb2 import DicomFile
from nodes.convert_dicom_to_json import convert_dicom_to_json
from nodes._test_fixtures import DicomTestContext, build_ct_fixture, NOT_DICOM_BYTES


def test_convert_dicom_to_json_known_structure():
    ax = DicomTestContext()
    result = convert_dicom_to_json(ax, DicomFile(data=build_ct_fixture()))
    assert result.error == ""
    doc = json.loads(result.json)
    # DICOM JSON Model (PS3.18 Annex F) keys tags as 8-char uppercase hex
    # "GGGGEEEE" with no separator -- an independently-published format, not
    # something this package invents.
    assert "00100010" in doc  # PatientName
    assert doc["00100010"]["vr"] == "PN"
    assert doc["00100010"]["Value"][0]["Alphabetic"] == "Test^Patient"
    assert doc["00280010"]["Value"] == [512]  # Rows


def test_convert_dicom_to_json_malformed_returns_error():
    ax = DicomTestContext()
    result = convert_dicom_to_json(ax, DicomFile(data=NOT_DICOM_BYTES))
    assert result.error != ""
    assert result.json == ""
