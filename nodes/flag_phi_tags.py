from gen.messages_pb2 import DicomFile, PHIFlagsReport
from gen.axiom_context import AxiomContext
from nodes._dicom_common import DicomLoadError, load_dataset, phi_report


def flag_phi_tags(ax: AxiomContext, input: DicomFile) -> PHIFlagsReport:
    """Scan a DICOM file's header against the DICOM PS3.15 Basic Application
    Level Confidentiality Profile's standard attribute table and report
    every present element that the profile classifies as PII/PHI-bearing --
    its tag, keyword, VR, current value, a category (patient_identity,
    dates, physician, institution, device, uid, free_text), and the
    profile's recommended action (blank/remove/replace_uid). contains_phi
    is true whenever at least one such element is present with a
    non-empty value. This is a detector only -- it does not modify the
    file (see DeidentifyDicom). Malformed input returns a structured error
    rather than crashing.
    """
    try:
        ds = load_dataset(input.data)
    except DicomLoadError as exc:
        return PHIFlagsReport(error=str(exc))

    out = PHIFlagsReport()
    found = phi_report(ds, keep_dates=False, retain_device_identity=False)
    for tag, keyword, vr, value, category, action in found:
        out.phi_tags.add(
            tag=tag, keyword=keyword, vr=vr, value=value, category=category, action=action
        )
    out.contains_phi = len(found) > 0
    out.total_elements_scanned = len(list(ds))
    return out
