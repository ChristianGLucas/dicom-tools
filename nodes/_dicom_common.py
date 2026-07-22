"""Shared helpers for the dicom-tools node package.

Not a node itself -- imported by the node modules. Centralizes DICOM
dataset loading, tag/value rendering, and the PS3.15 de-identification
attribute table so each node stays a thin wrapper around pydicom.
"""
from __future__ import annotations

import hashlib
import io
import uuid
from typing import Optional

import pydicom
from pydicom.datadict import DicomDictionary, tag_for_keyword
from pydicom.tag import Tag, BaseTag
from pydicom.multival import MultiValue
from pydicom.valuerep import PersonName

# ---------------------------------------------------------------------------
# Input-size caps (input -> cost bound, enforced before any parsing/allocation)
# ---------------------------------------------------------------------------
MAX_FILE_BYTES = 8 * 1024 * 1024       # single-file nodes
MAX_BATCH_FILES = 200                   # BuildDicomHierarchy file count
MAX_BATCH_TOTAL_BYTES = 25 * 1024 * 1024  # BuildDicomHierarchy total bytes
MAX_ELEMENTS_REPORTED = 2000            # cap on flat top-level elements returned
MAX_JSON_BYTES = 8 * 1024 * 1024        # ConvertJsonToDicom input cap


class DicomLoadError(Exception):
    """Raised when input bytes cannot be parsed as a DICOM dataset."""


def load_dataset(data: bytes) -> pydicom.Dataset:
    """Parse raw bytes into a pydicom Dataset.

    Accepts both full DICOM Part 10 files (128-byte preamble + "DICM" magic
    + file-meta group) and "meta-less" bare datasets some PACS exports use
    (no preamble; pydicom's `force=True` falls back to Explicit VR Little
    Endian... actually Implicit VR Little Endian when no transfer syntax is
    declared -- this is pydicom's own documented, standard behavior for this
    common real-world case, not a bespoke reinterpretation).
    """
    if not data:
        raise DicomLoadError("empty input: no bytes provided")
    if len(data) > MAX_FILE_BYTES:
        raise DicomLoadError(
            f"input exceeds {MAX_FILE_BYTES} byte cap (got {len(data)} bytes)"
        )
    try:
        ds = pydicom.dcmread(io.BytesIO(data), force=True)
    except Exception as exc:  # pydicom can raise many different exception types
        raise DicomLoadError(f"failed to parse DICOM stream: {exc}") from exc

    # pydicom's `force=True` is deliberately permissive -- it will "parse" almost
    # any bytes into SOME sequence of (tag, length, value) triples even when the
    # input is not DICOM at all (e.g. a plain-text file), rather than raising.
    # A genuine DICOM dataset always contains at least one element whose tag is
    # recognized by the standard PS3.6 dictionary; require that here so a caller
    # who accidentally sends a non-DICOM file gets a clear, structured error
    # instead of a bogus "successfully parsed" result full of garbage elements.
    if not any(elem.keyword for elem in ds):
        raise DicomLoadError(
            "input does not appear to be a DICOM dataset "
            "(no recognized standard data elements found)"
        )
    return ds


def format_tag(tag: BaseTag) -> str:
    return f"{tag.group:04X},{tag.element:04X}"


def is_private_tag(tag: BaseTag) -> bool:
    # Per the DICOM standard, private data-element groups are odd-numbered
    # (excluding group 0000/0002 which are even and reserved for command/meta).
    return tag.group % 2 == 1


def render_value(elem) -> str:
    """Render a data element's value as a display string.

    Binary VRs (OB/OW/OF/UN/OD/OL/OV) and pixel data are never rendered as
    raw bytes -- only a size marker -- to keep output bounded and to avoid
    stuffing binary blobs into a string field.
    """
    if elem.VR == "SQ":
        try:
            n = len(elem.value)
        except Exception:
            n = 0
        return f"<sequence: {n} item(s)>"
    if elem.VR in ("OB", "OW", "OF", "OD", "OL", "OV", "UN"):
        try:
            n = len(elem.value) if elem.value is not None else 0
        except Exception:
            n = 0
        return f"<binary: {n} byte(s)>"
    value = elem.value
    if value is None:
        return ""
    if isinstance(value, MultiValue):
        return "\\".join(_scalar_str(v) for v in value)
    return _scalar_str(value)


def _scalar_str(v) -> str:
    if isinstance(v, PersonName):
        return str(v)
    if isinstance(v, bytes):
        return f"<binary: {len(v)} byte(s)>"
    return str(v)


def dataset_to_elements(ds: pydicom.Dataset, limit: int = MAX_ELEMENTS_REPORTED):
    """Yield (tag, keyword, vr, value_str, is_private, is_sequence) for the
    top-level elements of a dataset, capped at `limit` entries."""
    count = 0
    for elem in ds:
        if count >= limit:
            break
        tag = elem.tag
        yield (
            format_tag(tag),
            elem.keyword or "",
            elem.VR or "",
            render_value(elem),
            is_private_tag(tag),
            elem.VR == "SQ",
        )
        count += 1


def safe_get(ds: pydicom.Dataset, keyword: str, default: str = "") -> str:
    try:
        v = getattr(ds, keyword, default)
        if v is None:
            return default
        if isinstance(v, PersonName):
            return str(v)
        return str(v)
    except Exception:
        return default


def parse_tag_or_keyword(s: str) -> Optional[int]:
    """Parse "0010,0010", "(0010,0010)", or a keyword like "PatientName"
    into an integer tag, or None if unrecognized."""
    if not s:
        return None
    cleaned = s.strip().strip("()").strip()
    if "," in cleaned:
        parts = cleaned.split(",")
        if len(parts) == 2:
            try:
                group = int(parts[0].strip(), 16)
                element = int(parts[1].strip(), 16)
                return (group << 16) | element
            except ValueError:
                return None
        return None
    tag = tag_for_keyword(cleaned)
    return tag


# ---------------------------------------------------------------------------
# PS3.15 Basic Application Level Confidentiality Profile -- curated subset.
#
# This is NOT the complete official attribute table (which runs to ~250
# entries across every IOD) -- it covers the standard's most commonly cited
# PHI-bearing attributes (patient identity, dates/times, referring/performing
# physicians, institution, device, free-text comments, and the core UIDs).
# See the retrospective for the full list of what was deliberately left out.
#
# action: "blank"       -> Type-2 required attribute, value zeroed (DICOM 'Z')
#         "remove"      -> attribute deleted entirely (DICOM 'X')
#         "replace_uid" -> replaced with a deterministic derived UID (DICOM 'U')
# ---------------------------------------------------------------------------
CONFIDENTIALITY_PROFILE = [
    ("0010,0010", "patient_identity", "blank"),    # PatientName
    ("0010,0020", "patient_identity", "blank"),    # PatientID
    ("0010,0030", "dates", "blank"),                # PatientBirthDate
    ("0010,0032", "dates", "remove"),               # PatientBirthTime
    ("0010,1000", "patient_identity", "remove"),    # OtherPatientIDs
    ("0010,1001", "patient_identity", "remove"),    # OtherPatientNames
    ("0010,1040", "patient_identity", "remove"),    # PatientAddress
    ("0010,2154", "patient_identity", "remove"),    # PatientTelephoneNumbers
    ("0010,2160", "patient_identity", "remove"),    # EthnicGroup
    ("0010,4000", "free_text", "remove"),           # PatientComments
    ("0010,1010", "patient_identity", "remove"),    # PatientAge
    ("0010,1020", "patient_identity", "remove"),    # PatientSize
    ("0010,1030", "patient_identity", "remove"),    # PatientWeight
    ("0010,1080", "patient_identity", "remove"),    # MilitaryRank
    ("0010,1081", "patient_identity", "remove"),    # BranchOfService
    ("0010,2180", "patient_identity", "remove"),    # Occupation
    ("0010,21B0", "free_text", "remove"),           # AdditionalPatientHistory
    ("0010,1090", "patient_identity", "remove"),    # MedicalRecordLocator
    ("0008,0090", "physician", "blank"),            # ReferringPhysicianName
    ("0008,0092", "physician", "remove"),           # ReferringPhysicianAddress
    ("0008,0094", "physician", "remove"),           # ReferringPhysicianTelephoneNumbers
    ("0008,1048", "physician", "remove"),           # PhysiciansOfRecord
    ("0008,1050", "physician", "remove"),           # PerformingPhysicianName
    ("0008,1060", "physician", "remove"),           # NameOfPhysiciansReadingStudy
    ("0008,1070", "physician", "remove"),           # OperatorsName
    ("0040,0006", "physician", "remove"),           # ScheduledPerformingPhysicianName
    ("0032,1032", "physician", "remove"),           # RequestingPhysician
    ("0032,1033", "institution", "remove"),         # RequestingService
    ("0008,0080", "institution", "remove"),         # InstitutionName
    ("0008,0081", "institution", "remove"),         # InstitutionAddress
    ("0008,1040", "institution", "remove"),         # InstitutionalDepartmentName
    ("0008,1010", "institution", "remove"),         # StationName
    ("0008,0070", "device", "remove"),              # Manufacturer
    ("0008,1090", "device", "remove"),              # ManufacturerModelName
    ("0018,1000", "device", "remove"),              # DeviceSerialNumber
    ("0008,0020", "dates", "remove"),               # StudyDate
    ("0008,0021", "dates", "remove"),               # SeriesDate
    ("0008,0022", "dates", "remove"),               # AcquisitionDate
    ("0008,0023", "dates", "remove"),               # ContentDate
    ("0008,0030", "dates", "remove"),               # StudyTime
    ("0008,0031", "dates", "remove"),               # SeriesTime
    ("0008,0032", "dates", "remove"),               # AcquisitionTime
    ("0008,0033", "dates", "remove"),               # ContentTime
    ("0020,4000", "free_text", "remove"),           # ImageComments
    ("0020,000D", "uid", "replace_uid"),            # StudyInstanceUID
    ("0020,000E", "uid", "replace_uid"),            # SeriesInstanceUID
    ("0008,0018", "uid", "replace_uid"),            # SOPInstanceUID
    ("0020,0052", "uid", "replace_uid"),            # FrameOfReferenceUID
]


def derive_uid(original_value: str) -> str:
    """Deterministically derive a replacement DICOM UID from an original UID
    value: same input always yields the same output (required so a retried
    invocation -- Axiom's at-least-once guarantee -- produces an identical
    result). Uses the DICOM PS3.5 Annex B "2.25." UUID-derived-UID root: a
    UUIDv5 (namespace + name, deterministic) reduced to its 128-bit integer.
    """
    ns_uuid = uuid.uuid5(uuid.NAMESPACE_OID, original_value)
    n = int(ns_uuid.hex, 16)
    return f"2.25.{n}"


def phi_report(ds: pydicom.Dataset, keep_dates: bool, retain_device_identity: bool):
    """Return a list of (tag, keyword, vr, value_str, category, action) for
    every CONFIDENTIALITY_PROFILE attribute present with a non-empty value."""
    found = []
    for tag_str, category, action in CONFIDENTIALITY_PROFILE:
        tag_int = parse_tag_or_keyword(tag_str)
        if tag_int is None or tag_int not in ds:
            continue
        elem = ds[tag_int]
        value_str = render_value(elem)
        if value_str == "":
            continue
        effective_action = action
        if category == "dates" and keep_dates:
            effective_action = "keep"
        if category == "device" and retain_device_identity:
            effective_action = "keep"
        found.append(
            (
                format_tag(elem.tag),
                elem.keyword or "",
                elem.VR or "",
                value_str,
                category,
                effective_action,
            )
        )
    return found


def deidentify(ds: pydicom.Dataset, keep_dates: bool, retain_device_identity: bool):
    """Mutate `ds` in place per CONFIDENTIALITY_PROFILE. Returns
    (removed_tags, replaced_tags) as lists of "GGGG,EEEE Keyword" strings."""
    removed = []
    replaced = []
    for tag_str, category, action in CONFIDENTIALITY_PROFILE:
        tag_int = parse_tag_or_keyword(tag_str)
        if tag_int is None or tag_int not in ds:
            continue
        if category == "dates" and keep_dates:
            continue
        if category == "device" and retain_device_identity:
            continue
        tag = Tag(tag_int)
        keyword = ds[tag_int].keyword or ""
        label = f"{format_tag(tag)} {keyword}".strip()
        if action == "blank":
            vr = ds[tag_int].VR
            ds[tag_int].value = "" if vr != "SQ" else []
            removed.append(label)
        elif action == "remove":
            del ds[tag_int]
            removed.append(label)
        elif action == "replace_uid":
            original = str(ds[tag_int].value)
            ds[tag_int].value = derive_uid(original)
            replaced.append(label)
    # Standard supplemental attributes marking a de-identified instance.
    ds.PatientIdentityRemoved = "YES"
    ds.DeidentificationMethod = (
        "dicom-tools DeidentifyDicom - PS3.15 Basic Profile subset"
    )
    return removed, replaced


def save_dataset_bytes(ds: pydicom.Dataset, implicit_vr=None, little_endian=None) -> bytes:
    buf = io.BytesIO()
    if implicit_vr is None and little_endian is None:
        ds.save_as(buf, enforce_file_format=False)
    else:
        ds.save_as(buf, enforce_file_format=False, implicit_vr=implicit_vr, little_endian=little_endian)
    return buf.getvalue()
