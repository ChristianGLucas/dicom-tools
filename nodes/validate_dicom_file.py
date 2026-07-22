from gen.messages_pb2 import DicomFile, ValidationResult
from gen.axiom_context import AxiomContext
from nodes._dicom_common import DicomLoadError, load_dataset

REQUIRED_TAGS = [
    ("SOPClassUID", "0008,0016"),
    ("SOPInstanceUID", "0008,0018"),
    ("StudyInstanceUID", "0020,000D"),
    ("SeriesInstanceUID", "0020,000E"),
]


def validate_dicom_file(ax: AxiomContext, input: DicomFile) -> ValidationResult:
    """Check whether bytes form a well-formed DICOM file -- the 128-byte
    preamble and "DICM" magic (has_preamble/has_dicm_magic; a "meta-less"
    bare dataset without them can still parse and be flagged separately),
    that the stream decodes without error, and that the mandatory
    identifying elements (SOPClassUID, SOPInstanceUID, StudyInstanceUID,
    SeriesInstanceUID) are present. is_valid is true only when the file
    parses AND none of those required tags are missing; every problem
    found is listed in errors/missing_required_tags rather than raising.
    """
    data = input.data
    has_dicm_magic = len(data) >= 132 and data[128:132] == b"DICM"
    out = ValidationResult(has_preamble=has_dicm_magic, has_dicm_magic=has_dicm_magic)

    try:
        ds = load_dataset(data)
    except DicomLoadError as exc:
        out.is_valid = False
        out.errors.append(str(exc))
        return out

    missing = []
    for keyword, tag in REQUIRED_TAGS:
        value = getattr(ds, keyword, None)
        if not value:
            missing.append(f"{tag} {keyword}")
    out.missing_required_tags.extend(missing)
    out.is_valid = len(missing) == 0
    return out
