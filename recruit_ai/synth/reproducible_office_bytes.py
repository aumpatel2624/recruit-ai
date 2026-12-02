"""Serialise Word and Excel documents byte for byte reproducibly."""

import io
import re
import zipfile

from .reference_date import AS_OF

ZIP_TIME = (AS_OF.year, AS_OF.month, AS_OF.day, 0, 0, 0)
W3C_TIME = f"{AS_OF.isoformat()}T00:00:00Z"


def normalise_zip(data):
    """Strip wall-clock timestamps from an Office (zip) document."""
    source = zipfile.ZipFile(io.BytesIO(data))
    target = io.BytesIO()
    with zipfile.ZipFile(target, "w") as out:
        for name in source.namelist():
            body = source.read(name)
            if name == "docProps/core.xml":
                body = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*",
                              lambda m: m.group(1) + W3C_TIME.encode(), body)
            info = zipfile.ZipInfo(name, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            out.writestr(info, body)
    return target.getvalue()


def office_bytes(document):
    """Serialise a python-docx Document or openpyxl Workbook reproducibly."""
    buffer = io.BytesIO()
    document.save(buffer)
    return normalise_zip(buffer.getvalue())
