from gen.messages_pb2 import DicomFile, JsonInput
from nodes.convert_json_to_dicom import convert_json_to_dicom
from nodes.convert_dicom_to_json import convert_dicom_to_json
from nodes.parse_dicom_metadata import parse_dicom_metadata
from nodes._test_fixtures import DicomTestContext, build_ct_fixture


def test_convert_json_to_dicom_known_document():
    ax = DicomTestContext()
    # A hand-written DICOM JSON Model document (PS3.18 Annex F format) --
    # independent of our own ConvertDicomToJson node.
    doc = (
        '{"00100010": {"vr": "PN", "Value": [{"Alphabetic": "Hand^Written"}]},'
        ' "00280010": {"vr": "US", "Value": [256]}}'
    )
    result = convert_json_to_dicom(ax, JsonInput(json=doc))
    assert result.error == ""
    assert len(result.data) > 0

    parsed = parse_dicom_metadata(ax, DicomFile(data=result.data))
    assert parsed.error == ""
    by_tag = {e.tag: e for e in parsed.elements}
    assert by_tag["0010,0010"].value == "Hand^Written"
    assert by_tag["0028,0010"].value == "256"


def test_convert_json_to_dicom_round_trips_with_convert_dicom_to_json():
    ax = DicomTestContext()
    original = build_ct_fixture()
    json_result = convert_dicom_to_json(ax, DicomFile(data=original))
    back_result = convert_json_to_dicom(ax, JsonInput(json=json_result.json))
    assert back_result.error == ""

    reparsed = parse_dicom_metadata(ax, DicomFile(data=back_result.data))
    assert reparsed.patient_id == "TESTID001"
    assert reparsed.study_instance_uid == "1.2.3.4.100"
    assert reparsed.modality == "CT"


def test_convert_json_to_dicom_malformed_json_returns_error():
    ax = DicomTestContext()
    result = convert_json_to_dicom(ax, JsonInput(json="{not valid json"))
    assert result.error != ""
    assert result.data == b""


def test_convert_json_to_dicom_empty_input_returns_error():
    ax = DicomTestContext()
    result = convert_json_to_dicom(ax, JsonInput(json=""))
    assert result.error != ""
