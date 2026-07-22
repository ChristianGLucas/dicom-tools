"""Test-only fixtures: a from-scratch, hand-rolled binary DICOM (Implicit VR
Little Endian, meta-less/bare dataset) encoder used as an INDEPENDENT oracle
for the node tests. It deliberately does NOT use pydicom to build the bytes,
so a test asserting pydicom-parsed values against these hand-encoded values
is checking pydicom's behavior against ground truth we control byte-for-byte,
not merely round-tripping pydicom against itself.

DICOM Implicit VR Little Endian element encoding:
    2 bytes group (LE) + 2 bytes element (LE) + 4 bytes length (LE) + value
Strings pad to even length with a trailing space (0x20); UI (UID) strings
pad with a trailing NUL (0x00) per the DICOM standard.
"""
import struct


def _elem(group: int, element: int, value: bytes, pad: bytes = b" ") -> bytes:
    if len(value) % 2 != 0:
        value += pad
    return struct.pack("<HHI", group, element, len(value)) + value


def _s(v: str) -> bytes:
    return v.encode("ascii")


def _ui(group: int, element: int, v: str) -> bytes:
    return _elem(group, element, _s(v), pad=b"\x00")


def _str_elem(group: int, element: int, v: str) -> bytes:
    return _elem(group, element, _s(v))


def _us(group: int, element: int, v: int) -> bytes:
    return _elem(group, element, struct.pack("<H", v))


def build_ct_fixture(
    patient_name="Test^Patient",
    patient_id="TESTID001",
    study_uid="1.2.3.4.100",
    series_uid="1.2.3.4.200",
    sop_uid="1.2.3.4.5.6.7.8.9.0",
    sop_class_uid="1.2.840.10008.5.1.4.1.1.7",
    modality="CT",
    rows=512,
    columns=512,
    include_phi=True,
    frame_of_reference_uid="1.2.3.4.300",
) -> bytes:
    """A hand-encoded, meta-less Implicit VR LE DICOM dataset with known,
    independently-verifiable tag values -- the golden fixture for most node
    tests below."""
    buf = b""
    buf += _ui(0x0008, 0x0016, sop_class_uid)      # SOPClassUID
    buf += _ui(0x0008, 0x0018, sop_uid)            # SOPInstanceUID
    buf += _str_elem(0x0008, 0x0020, "20240115")   # StudyDate
    buf += _str_elem(0x0008, 0x0030, "093000")     # StudyTime
    buf += _str_elem(0x0008, 0x0060, modality)     # Modality
    if include_phi:
        buf += _str_elem(0x0008, 0x0070, "Acme Scanners Inc")   # Manufacturer
        buf += _str_elem(0x0008, 0x0080, "General Hospital")    # InstitutionName
        buf += _str_elem(0x0008, 0x0090, "Dr^Referring")        # ReferringPhysicianName
    buf += _str_elem(0x0008, 0x1030, "CT Chest")    # StudyDescription
    buf += _str_elem(0x0008, 0x103E, "Axial CT")    # SeriesDescription
    if include_phi:
        buf += _str_elem(0x0010, 0x0010, patient_name)  # PatientName
        buf += _str_elem(0x0010, 0x0020, patient_id)    # PatientID
        buf += _str_elem(0x0010, 0x0030, "19800101")    # PatientBirthDate
    buf += _str_elem(0x0010, 0x0040, "M")           # PatientSex (not PHI-flagged)
    buf += _ui(0x0020, 0x000D, study_uid)           # StudyInstanceUID
    buf += _ui(0x0020, 0x000E, series_uid)          # SeriesInstanceUID
    buf += _ui(0x0020, 0x0052, frame_of_reference_uid)  # FrameOfReferenceUID
    buf += _str_elem(0x0020, 0x0011, "1")           # SeriesNumber
    buf += _str_elem(0x0020, 0x0013, "1")           # InstanceNumber
    buf += _us(0x0028, 0x0010, rows)                # Rows
    buf += _us(0x0028, 0x0011, columns)             # Columns
    buf += _us(0x0028, 0x0100, 16)                  # BitsAllocated
    buf += _us(0x0028, 0x0101, 16)                  # BitsStored
    buf += _us(0x0028, 0x0103, 0)                   # PixelRepresentation
    buf += _str_elem(0x0028, 0x0004, "MONOCHROME2")  # PhotometricInterpretation
    buf += _str_elem(0x0028, 0x0030, "0.5\\0.5")     # PixelSpacing
    buf += _str_elem(0x0018, 0x0050, "1.0")          # SliceThickness
    buf += _str_elem(0x0028, 0x1050, "40")           # WindowCenter
    buf += _str_elem(0x0028, 0x1051, "400")          # WindowWidth
    buf += _str_elem(0x0028, 0x1052, "0")            # RescaleIntercept
    buf += _str_elem(0x0028, 0x1053, "1")            # RescaleSlope
    return buf


def build_minimal_no_pixel_fixture() -> bytes:
    """A minimal, valid dataset with no PixelData / geometry tags at all --
    used to exercise the "absent, not an error" paths."""
    buf = b""
    buf += _ui(0x0008, 0x0016, "1.2.840.10008.5.1.4.1.1.7")
    buf += _ui(0x0008, 0x0018, "1.2.3.4.5.6.7.8.9.1")
    buf += _ui(0x0020, 0x000D, "1.2.3.4.101")
    buf += _ui(0x0020, 0x000E, "1.2.3.4.201")
    return buf


def build_missing_required_fixture() -> bytes:
    """Parses fine as DICOM, but is missing SeriesInstanceUID/StudyInstanceUID
    -- used to test ValidateDicomFile's missing_required_tags path."""
    buf = b""
    buf += _ui(0x0008, 0x0016, "1.2.840.10008.5.1.4.1.1.7")
    buf += _ui(0x0008, 0x0018, "1.2.3.4.5.6.7.8.9.2")
    buf += _str_elem(0x0008, 0x0060, "CT")
    return buf


NOT_DICOM_BYTES = b"this is definitely not a dicom file, just plain text padding"


class DicomTestContext:
    """Minimal AxiomContext implementation shared by every node test."""

    class _Logger:
        def debug(self, msg: str, **attrs) -> None: pass
        def info(self, msg: str, **attrs) -> None: pass
        def warn(self, msg: str, **attrs) -> None: pass
        def error(self, msg: str, **attrs) -> None: pass

    class _Secrets:
        def __init__(self, m: dict, revoked: set) -> None:
            self._m = m or {}
            self._revoked = revoked or set()

        def get(self, name: str):
            v = self._m.get(name)
            return (v, True) if v is not None else ("", False)

        def status(self, name: str):
            from gen.axiom_context import SecretStatus
            if name in self._m:
                return SecretStatus.AVAILABLE
            if name in self._revoked:
                return SecretStatus.REVOKED
            return SecretStatus.UNSET

    def __init__(self, secrets_map: dict = None, revoked_names: set = None) -> None:
        self.log = self._Logger()
        self.secrets = self._Secrets(secrets_map or {}, revoked_names)
        self.execution_id = "test-execution-id"
        self.flow_id = "test-flow-id"
        self.tenant_id = "test-tenant-id"
