from gen.messages_pb2 import DicomFileList, DicomHierarchy
from gen.axiom_context import AxiomContext
from nodes._dicom_common import (
    DicomLoadError,
    load_dataset,
    MAX_BATCH_FILES,
    MAX_BATCH_TOTAL_BYTES,
)


def build_dicom_hierarchy(ax: AxiomContext, input: DicomFileList) -> DicomHierarchy:
    """Group a batch of raw DICOM files into their Study -> Series ->
    Instance tree (StudyInstanceUID/SeriesInstanceUID/SOPInstanceUID plus
    StudyDate/StudyDescription, SeriesNumber/SeriesDescription/Modality,
    InstanceNumber), the way a PACS worklist would. Files that fail to parse
    (or lack a StudyInstanceUID) are skipped and reported by index in
    `errors` rather than aborting the whole batch. Capped at 200 files and
    25 MiB of total input bytes per call -- an over-cap request returns a
    structured error listing the cap that was hit instead of allocating
    unbounded memory.
    """
    files = list(input.files)
    out = DicomHierarchy()

    if len(files) > MAX_BATCH_FILES:
        out.errors.append(
            f"batch exceeds {MAX_BATCH_FILES}-file cap (got {len(files)} files)"
        )
        return out
    total_bytes = sum(len(f) for f in files)
    if total_bytes > MAX_BATCH_TOTAL_BYTES:
        out.errors.append(
            f"batch exceeds {MAX_BATCH_TOTAL_BYTES}-byte total cap (got {total_bytes} bytes)"
        )
        return out

    # study_uid -> {"date":.., "desc":.., "series": {series_uid -> {...}}}
    studies = {}
    processed = 0

    for idx, raw in enumerate(files):
        try:
            ds = load_dataset(raw)
        except DicomLoadError as exc:
            out.errors.append(f"file[{idx}]: {exc}")
            continue

        study_uid = str(getattr(ds, "StudyInstanceUID", "") or "")
        if not study_uid:
            out.errors.append(f"file[{idx}]: missing StudyInstanceUID, skipped")
            continue
        series_uid = str(getattr(ds, "SeriesInstanceUID", "") or "")
        sop_uid = str(getattr(ds, "SOPInstanceUID", "") or "")

        study = studies.setdefault(
            study_uid,
            {
                "date": str(getattr(ds, "StudyDate", "") or ""),
                "desc": str(getattr(ds, "StudyDescription", "") or ""),
                "series": {},
            },
        )
        if series_uid:
            series = study["series"].setdefault(
                series_uid,
                {
                    "number": str(getattr(ds, "SeriesNumber", "") or ""),
                    "desc": str(getattr(ds, "SeriesDescription", "") or ""),
                    "modality": str(getattr(ds, "Modality", "") or ""),
                    "instances": [],
                },
            )
            if sop_uid:
                try:
                    instance_number = int(getattr(ds, "InstanceNumber", 0) or 0)
                except (TypeError, ValueError):
                    instance_number = 0
                series["instances"].append((sop_uid, instance_number))
        processed += 1

    for study_uid, study in studies.items():
        study_msg = out.studies.add(
            study_instance_uid=study_uid,
            study_date=study["date"],
            study_description=study["desc"],
        )
        for series_uid, series in study["series"].items():
            series_msg = study_msg.series.add(
                series_instance_uid=series_uid,
                series_number=series["number"],
                series_description=series["desc"],
                modality=series["modality"],
            )
            for sop_uid, instance_number in series["instances"]:
                series_msg.instances.add(
                    sop_instance_uid=sop_uid, instance_number=instance_number
                )

    out.files_processed = processed
    return out
