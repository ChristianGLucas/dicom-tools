from gen.messages_pb2 import DicomFile
from nodes.get_image_geometry import get_image_geometry
from nodes._test_fixtures import (
    DicomTestContext,
    build_ct_fixture,
    build_minimal_no_pixel_fixture,
    NOT_DICOM_BYTES,
)


def test_get_image_geometry_known_values():
    ax = DicomTestContext()
    result = get_image_geometry(ax, DicomFile(data=build_ct_fixture()))
    assert result.error == ""
    assert result.modality == "CT"
    assert result.rows == 512
    assert result.columns == 512
    assert result.bits_allocated == 16
    assert result.bits_stored == 16
    assert result.pixel_representation == 0
    assert result.photometric_interpretation == "MONOCHROME2"
    assert list(result.pixel_spacing) == [0.5, 0.5]
    assert abs(result.slice_thickness - 1.0) < 1e-9
    assert list(result.window_center) == [40.0]
    assert list(result.window_width) == [400.0]
    assert result.rescale_slope == 1.0
    assert result.rescale_intercept == 0.0
    # No PixelData element in the fixture -> has_pixel_data is false, no error.
    assert result.has_pixel_data is False


def test_get_image_geometry_missing_tags_not_an_error():
    ax = DicomTestContext()
    result = get_image_geometry(ax, DicomFile(data=build_minimal_no_pixel_fixture()))
    assert result.error == ""
    assert result.rows == 0
    assert result.columns == 0
    assert list(result.pixel_spacing) == []
    assert result.has_pixel_data is False


def test_get_image_geometry_malformed_returns_error():
    ax = DicomTestContext()
    result = get_image_geometry(ax, DicomFile(data=NOT_DICOM_BYTES))
    assert result.error != ""
