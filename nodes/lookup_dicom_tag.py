from pydicom.datadict import DicomDictionary

from gen.messages_pb2 import TagQuery, TagInfo
from gen.axiom_context import AxiomContext
from nodes._dicom_common import parse_tag_or_keyword, format_tag
from pydicom.tag import Tag


def lookup_dicom_tag(ax: AxiomContext, input: TagQuery) -> TagInfo:
    """Look up one DICOM tag or dictionary keyword in the standard PS3.6
    data dictionary -- accepts "0010,0010", "(0010,0010)", or a keyword
    like "PatientName" -- and returns its canonical tag, keyword, VR,
    human-readable name, and whether it is a retired attribute. found=false
    for an unrecognized tag/keyword (private-vendor tags outside the
    standard dictionary are not an error, just not found).
    """
    tag_int = parse_tag_or_keyword(input.tag_or_keyword)
    if tag_int is None:
        return TagInfo(found=False)

    entry = DicomDictionary.get(tag_int)
    if entry is None:
        return TagInfo(tag=format_tag(Tag(tag_int)), found=False)

    vr, vm, name, retired, keyword = entry
    return TagInfo(
        tag=format_tag(Tag(tag_int)),
        keyword=keyword,
        vr=vr,
        name=name,
        is_retired=bool(retired),
        found=True,
    )
