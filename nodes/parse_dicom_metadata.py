from gen.messages_pb2 import DicomFile, DicomMetadata
from gen.axiom_context import AxiomContext
from nodes._dicom_common import DicomLoadError, load_dataset, dataset_to_elements, safe_get


def parse_dicom_metadata(ax: AxiomContext, input: DicomFile) -> DicomMetadata:
    """Parse a raw DICOM file's header into every top-level data element
    (tag, dictionary keyword, VR, string-rendered value) plus convenience
    fields for the most commonly needed attributes (UIDs, modality, patient
    ID, manufacturer, transfer syntax, implicit/explicit-VR + endianness).
    Malformed input returns a structured error rather than crashing.
    """
    try:
        ds = load_dataset(input.data)
    except DicomLoadError as exc:
        return DicomMetadata(error=str(exc))

    file_meta = getattr(ds, "file_meta", None)
    transfer_syntax = ""
    if file_meta is not None and "TransferSyntaxUID" in file_meta:
        transfer_syntax = str(file_meta.TransferSyntaxUID)

    out = DicomMetadata(
        sop_class_uid=safe_get(ds, "SOPClassUID"),
        sop_instance_uid=safe_get(ds, "SOPInstanceUID"),
        study_instance_uid=safe_get(ds, "StudyInstanceUID"),
        series_instance_uid=safe_get(ds, "SeriesInstanceUID"),
        modality=safe_get(ds, "Modality"),
        patient_id=safe_get(ds, "PatientID"),
        manufacturer=safe_get(ds, "Manufacturer"),
        transfer_syntax_uid=transfer_syntax,
        is_implicit_vr=bool(getattr(ds, "is_implicit_VR", False)),
        is_little_endian=bool(getattr(ds, "is_little_endian", True)),
    )
    for tag, keyword, vr, value, is_private, is_sequence in dataset_to_elements(ds):
        out.elements.add(
            tag=tag,
            keyword=keyword,
            vr=vr,
            value=value,
            is_private=is_private,
            is_sequence=is_sequence,
        )
    return out
