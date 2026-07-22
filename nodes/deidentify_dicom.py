from gen.messages_pb2 import DeidentifyRequest, DeidentifyResult
from gen.axiom_context import AxiomContext
from nodes._dicom_common import DicomLoadError, load_dataset, deidentify, save_dataset_bytes


def deidentify_dicom(ax: AxiomContext, input: DeidentifyRequest) -> DeidentifyResult:
    """Apply the DICOM PS3.15 Basic Application Level Confidentiality
    Profile to a file -- by default, PHI-bearing elements (patient
    identity, dates, physician/institution names, device identifiers,
    free-text comment fields) are removed or blanked, and UIDs
    (StudyInstanceUID/SeriesInstanceUID/SOPInstanceUID/FrameOfReferenceUID)
    are replaced with a deterministic derived UID (a stable hash of the
    original under a private root, so the SAME input always yields the
    SAME de-identified UIDs -- safe to call more than once for the same
    execution). Set options.keep_dates=true to retain date/time elements
    as-is instead of removing them; options.retain_device_identity=true
    keeps Manufacturer/ManufacturerModelName/DeviceSerialNumber instead of
    removing them. Returns the de-identified file bytes plus the list of
    tags removed and tags replaced. Malformed input returns a structured
    error rather than crashing.
    """
    try:
        ds = load_dataset(input.data)
    except DicomLoadError as exc:
        return DeidentifyResult(error=str(exc))

    keep_dates = bool(input.options.keep_dates)
    retain_device_identity = bool(input.options.retain_device_identity)

    removed, replaced = deidentify(ds, keep_dates=keep_dates, retain_device_identity=retain_device_identity)

    try:
        out_bytes = save_dataset_bytes(ds)
    except Exception as exc:
        return DeidentifyResult(error=f"failed to serialize de-identified dataset: {exc}")

    out = DeidentifyResult(
        data=out_bytes,
        total_actions=len(removed) + len(replaced),
    )
    out.removed_tags.extend(removed)
    out.replaced_tags.extend(replaced)
    return out
