import pydicom
import io

from gen.messages_pb2 import DeidentifyRequest, DeidentifyOptions
from nodes.deidentify_dicom import deidentify_dicom
from nodes._test_fixtures import DicomTestContext, build_ct_fixture, NOT_DICOM_BYTES


def test_deidentify_dicom_removes_and_blanks_phi():
    ax = DicomTestContext()
    result = deidentify_dicom(ax, DeidentifyRequest(data=build_ct_fixture()))
    assert result.error == ""
    assert result.total_actions > 0
    assert any("PatientName" in t for t in result.removed_tags)
    assert any("ReferringPhysicianName" in t for t in result.removed_tags)
    assert any("StudyInstanceUID" in t for t in result.replaced_tags)

    ds = pydicom.dcmread(io.BytesIO(result.data), force=True)
    assert str(getattr(ds, "PatientName", "")) == ""
    assert not hasattr(ds, "InstitutionName") or ds.InstitutionName == ""
    assert ds.PatientIdentityRemoved == "YES"
    assert ds.StudyInstanceUID != "1.2.3.4.100"  # remapped, not the original
    assert str(ds.StudyInstanceUID).startswith("2.25.")


def test_deidentify_dicom_is_deterministic():
    ax = DicomTestContext()
    r1 = deidentify_dicom(ax, DeidentifyRequest(data=build_ct_fixture()))
    r2 = deidentify_dicom(ax, DeidentifyRequest(data=build_ct_fixture()))
    ds1 = pydicom.dcmread(io.BytesIO(r1.data), force=True)
    ds2 = pydicom.dcmread(io.BytesIO(r2.data), force=True)
    assert str(ds1.StudyInstanceUID) == str(ds2.StudyInstanceUID)
    assert str(ds1.SeriesInstanceUID) == str(ds2.SeriesInstanceUID)


def test_deidentify_dicom_keep_dates_option():
    ax = DicomTestContext()
    result = deidentify_dicom(
        ax,
        DeidentifyRequest(
            data=build_ct_fixture(), options=DeidentifyOptions(keep_dates=True)
        ),
    )
    ds = pydicom.dcmread(io.BytesIO(result.data), force=True)
    assert str(ds.StudyDate) == "20240115"
    assert not any("StudyDate" in t for t in result.removed_tags)


def test_deidentify_dicom_retain_device_identity_option():
    ax = DicomTestContext()
    result = deidentify_dicom(
        ax,
        DeidentifyRequest(
            data=build_ct_fixture(),
            options=DeidentifyOptions(retain_device_identity=True),
        ),
    )
    ds = pydicom.dcmread(io.BytesIO(result.data), force=True)
    assert str(ds.Manufacturer) == "Acme Scanners Inc"


def test_deidentify_dicom_malformed_returns_error():
    ax = DicomTestContext()
    result = deidentify_dicom(ax, DeidentifyRequest(data=NOT_DICOM_BYTES))
    assert result.error != ""
    assert result.data == b""
