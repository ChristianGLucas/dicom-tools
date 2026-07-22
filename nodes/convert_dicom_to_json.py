from gen.messages_pb2 import DicomFile, DicomJsonResult
from gen.axiom_context import AxiomContext
from nodes._dicom_common import DicomLoadError, load_dataset

MAX_JSON_OUTPUT_BYTES = 8 * 1024 * 1024


def _bulk_data_handler(elem):
    # Large binary elements (pixel data, etc.) are never inlined into the
    # JSON output -- replaced with a placeholder BulkDataURI marker instead,
    # per the DICOM JSON Model's own mechanism for out-of-band bulk data.
    return f"bulk-data-omitted:{elem.tag}"


def convert_dicom_to_json(ax: AxiomContext, input: DicomFile) -> DicomJsonResult:
    """Convert a DICOM file's dataset into the DICOM JSON Model (PS3.18
    Annex F) -- the standard tag-keyed JSON representation used by
    DICOMweb (QIDO-RS/WADO-RS) APIs. Elements over 1024 bytes (pixel data,
    other large binary blobs) are replaced with a BulkDataURI placeholder
    rather than inlined, keeping output bounded. Round-trips losslessly
    with ConvertJsonToDicom for a well-formed dataset's non-bulk elements.
    Malformed input returns a structured error in the error field rather
    than crashing.
    """
    try:
        ds = load_dataset(input.data)
    except DicomLoadError as exc:
        return DicomJsonResult(error=str(exc))

    try:
        json_str = ds.to_json(bulk_data_element_handler=_bulk_data_handler)
    except Exception as exc:
        return DicomJsonResult(error=f"failed to convert dataset to JSON: {exc}")

    if len(json_str.encode("utf-8")) > MAX_JSON_OUTPUT_BYTES:
        return DicomJsonResult(
            error=f"resulting JSON exceeds {MAX_JSON_OUTPUT_BYTES} byte cap"
        )
    return DicomJsonResult(json=json_str)
