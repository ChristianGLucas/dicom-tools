import pydicom

from gen.messages_pb2 import JsonInput, DicomBytesResult
from gen.axiom_context import AxiomContext
from nodes._dicom_common import save_dataset_bytes, MAX_JSON_BYTES


def convert_json_to_dicom(ax: AxiomContext, input: JsonInput) -> DicomBytesResult:
    """Convert a DICOM JSON Model (PS3.18 Annex F) document -- as produced
    by ConvertDicomToJson or a DICOMweb QIDO-RS/WADO-RS response -- back
    into DICOM file bytes (written as a bare Implicit VR Little Endian
    dataset). Malformed or non-conformant JSON returns a structured error
    in the error field rather than crashing.
    """
    json_str = input.json
    if not json_str:
        return DicomBytesResult(error="empty input: no JSON provided")
    if len(json_str.encode("utf-8")) > MAX_JSON_BYTES:
        return DicomBytesResult(
            error=f"input exceeds {MAX_JSON_BYTES} byte cap"
        )

    try:
        ds = pydicom.Dataset.from_json(json_str)
    except Exception as exc:
        return DicomBytesResult(error=f"failed to parse DICOM JSON: {exc}")

    try:
        out_bytes = save_dataset_bytes(ds, implicit_vr=True, little_endian=True)
    except Exception as exc:
        return DicomBytesResult(error=f"failed to serialize dataset: {exc}")

    return DicomBytesResult(data=out_bytes)
