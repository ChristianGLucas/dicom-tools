from gen.messages_pb2 import DicomFile, ImageGeometry
from gen.axiom_context import AxiomContext
from nodes._dicom_common import DicomLoadError, load_dataset


def _floats(value):
    """Normalize a pydicom DS/IS value (scalar or multi-valued) to a list of floats."""
    if value is None:
        return []
    try:
        iter(value)
        if isinstance(value, (str, bytes)):
            raise TypeError
    except TypeError:
        try:
            return [float(value)]
        except (TypeError, ValueError):
            return []
    out = []
    for v in value:
        try:
            out.append(float(v))
        except (TypeError, ValueError):
            continue
    return out


def get_image_geometry(ax: AxiomContext, input: DicomFile) -> ImageGeometry:
    """Report a DICOM instance's image-plane and pixel geometry -- Modality,
    Rows, Columns, BitsAllocated/BitsStored, PixelRepresentation,
    PhotometricInterpretation, PixelSpacing, SliceThickness,
    WindowCenter/WindowWidth, RescaleSlope/RescaleIntercept, and
    NumberOfFrames -- WITHOUT decoding or returning any pixel data.
    has_pixel_data reports whether a PixelData element is present at all. A
    file with no PixelData or missing geometry tags returns zero/empty
    values for those fields plus has_pixel_data=false, not an error; only a
    file that fails to parse as DICOM at all returns a structured error.
    """
    try:
        ds = load_dataset(input.data)
    except DicomLoadError as exc:
        return ImageGeometry(error=str(exc))

    has_pixel_data = "PixelData" in ds

    out = ImageGeometry(
        modality=str(getattr(ds, "Modality", "") or ""),
        rows=int(getattr(ds, "Rows", 0) or 0),
        columns=int(getattr(ds, "Columns", 0) or 0),
        bits_allocated=int(getattr(ds, "BitsAllocated", 0) or 0),
        bits_stored=int(getattr(ds, "BitsStored", 0) or 0),
        pixel_representation=int(getattr(ds, "PixelRepresentation", 0) or 0),
        photometric_interpretation=str(getattr(ds, "PhotometricInterpretation", "") or ""),
        slice_thickness=(_floats(getattr(ds, "SliceThickness", None)) or [0.0])[0],
        rescale_slope=(_floats(getattr(ds, "RescaleSlope", None)) or [0.0])[0],
        rescale_intercept=(_floats(getattr(ds, "RescaleIntercept", None)) or [0.0])[0],
        number_of_frames=int(getattr(ds, "NumberOfFrames", 0) or 0),
        has_pixel_data=has_pixel_data,
    )
    out.pixel_spacing.extend(_floats(getattr(ds, "PixelSpacing", None)))
    out.window_center.extend(_floats(getattr(ds, "WindowCenter", None)))
    out.window_width.extend(_floats(getattr(ds, "WindowWidth", None)))
    return out
