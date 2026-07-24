from gen.messages_pb2 import DicomFileList
from nodes.build_dicom_hierarchy import build_dicom_hierarchy
from nodes._test_fixtures import DicomTestContext, build_ct_fixture, NOT_DICOM_BYTES


def test_build_dicom_hierarchy_groups_study_series_instance():
    ax = DicomTestContext()
    f1 = build_ct_fixture(sop_uid="1.2.3.4.5.6.7.8.9.1")
    f2 = build_ct_fixture(sop_uid="1.2.3.4.5.6.7.8.9.2")  # same study/series
    f3 = build_ct_fixture(
        study_uid="9.9.9.9",
        series_uid="9.9.9.10",
        sop_uid="9.9.9.11",
    )
    result = build_dicom_hierarchy(ax, DicomFileList(files=[f1, f2, f3]))
    assert list(result.errors) == []
    assert result.files_processed == 3
    assert len(result.studies) == 2

    by_study = {s.study_instance_uid: s for s in result.studies}
    study1 = by_study["1.2.3.4.100"]
    assert len(study1.series) == 1
    series1 = study1.series[0]
    assert series1.series_instance_uid == "1.2.3.4.200"
    assert series1.modality == "CT"
    sop_uids = {i.sop_instance_uid for i in series1.instances}
    assert sop_uids == {"1.2.3.4.5.6.7.8.9.1", "1.2.3.4.5.6.7.8.9.2"}

    study2 = by_study["9.9.9.9"]
    assert len(study2.series) == 1
    assert study2.series[0].series_instance_uid == "9.9.9.10"


def test_build_dicom_hierarchy_skips_bad_file_reports_error():
    ax = DicomTestContext()
    good = build_ct_fixture()
    result = build_dicom_hierarchy(ax, DicomFileList(files=[good, NOT_DICOM_BYTES]))
    assert result.files_processed == 1
    assert len(result.errors) == 1
    assert "file[1]" in result.errors[0]
    assert len(result.studies) == 1


def test_build_dicom_hierarchy_large_batch_does_not_crash():
    # No platform-duplicated size/count cap in this node -- payload size and
    # memory are the platform's job. Confirm a batch far larger than the old
    # 200-file cap still groups correctly instead of raising or truncating.
    ax = DicomTestContext()
    n = 500
    files = [build_ct_fixture(sop_uid=f"1.2.3.{i}") for i in range(n)]
    result = build_dicom_hierarchy(ax, DicomFileList(files=files))
    assert list(result.errors) == []
    assert result.files_processed == n
    assert len(result.studies) == 1
    assert len(result.studies[0].series) == 1
    assert len(result.studies[0].series[0].instances) == n
