import hashlib
from pathlib import Path
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from rest_framework import serializers

MAX_RESUME_SIZE = 8 * 1024 * 1024
MAX_PDF_PAGES = 40
MAX_EXTRACTED_CHARACTERS = 250_000
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def validate_resume(upload):
    filename = Path(upload.name).name
    extension = Path(filename).suffix.lower()
    if extension not in {".pdf", ".docx"}:
        raise serializers.ValidationError({"file": "Upload a PDF or DOCX resume."})
    if upload.size == 0 or upload.size > MAX_RESUME_SIZE:
        raise serializers.ValidationError({"file": "Resume must be between 1 byte and 8 MB."})

    header = upload.read(8)
    upload.seek(0)
    if extension == ".pdf" and not header.startswith(b"%PDF-"):
        raise serializers.ValidationError({"file": "This file does not contain a valid PDF signature."})
    if extension == ".docx":
        if not header.startswith(b"PK"):
            raise serializers.ValidationError({"file": "This file does not contain a valid DOCX signature."})
        if upload.content_type not in {None, "", "application/octet-stream", DOCX_MIME}:
            raise serializers.ValidationError({"file": "The file type does not match the DOCX extension."})
    if extension == ".pdf" and upload.content_type not in {None, "", "application/octet-stream", "application/pdf"}:
        raise serializers.ValidationError({"file": "The file type does not match the PDF extension."})
    return filename, extension


def resume_sha256(upload):
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return digest.hexdigest()


def extract_resume_text(upload, extension):
    upload.seek(0)
    try:
        if extension == ".pdf":
            reader = PdfReader(upload, strict=False)
            if reader.is_encrypted:
                raise serializers.ValidationError({"file": "Password-protected PDFs are not supported yet."})
            if len(reader.pages) > MAX_PDF_PAGES:
                raise serializers.ValidationError({"file": "PDF resumes must have 40 pages or fewer."})
            text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            with ZipFile(upload) as archive:
                required = {"[Content_Types].xml", "word/document.xml"}
                if not required.issubset(archive.namelist()):
                    raise serializers.ValidationError({"file": "This DOCX file is missing its document content."})
                if sum(item.file_size for item in archive.infolist()) > 24 * 1024 * 1024:
                    raise serializers.ValidationError({"file": "The uncompressed DOCX contents are too large."})
                document = ElementTree.fromstring(archive.read("word/document.xml"))
            namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            paragraphs = []
            for paragraph in document.iter(f"{namespace}p"):
                value = "".join(node.text or "" for node in paragraph.iter(f"{namespace}t"))
                if value.strip():
                    paragraphs.append(value)
            text = "\n".join(paragraphs)
    except serializers.ValidationError:
        raise
    except (BadZipFile, ElementTree.ParseError, PdfReadError, ValueError, OSError) as error:
        raise serializers.ValidationError({"file": "The resume is damaged or cannot be read."}) from error
    upload.seek(0)
    return text[:MAX_EXTRACTED_CHARACTERS].strip()
