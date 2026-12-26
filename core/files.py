"""قراءة المرفقات التعليمية بمكتبات Python الأساسية فقط."""
import base64
import io
import json
import re
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

IMAGES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
          ".webp": "image/webp", ".gif": "image/gif"}
TEXTS = {
    ".txt", ".md", ".csv", ".tsv", ".json", ".xml", ".tex", ".srt", ".vtt",
    ".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".cs", ".php", ".sql", ".css", ".r",
}
HTML = {".html", ".htm"}
OFFICE = {".docx", ".pptx", ".xlsx", ".odt", ".odp", ".ods", ".epub"}
OLD_OFFICE = {".doc": ".docx", ".ppt": ".pptx", ".xls": ".xlsx"}

ALLOWED_EXTENSIONS = set(IMAGES) | TEXTS | HTML | OFFICE | {".pdf", ".ipynb"}

MAX_FILE_BYTES = 15 * 1024 * 1024       # any file except PDF
MAX_PDF_BYTES = 50 * 1024 * 1024
MAX_PDF_SEND_BYTES = 10 * 1024 * 1024   # larger PDFs are reduced before sending
MAX_TEXT_CHARS = 100_000


class _HTMLText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in ("p", "br", "div", "li", "tr", "h1", "h2", "h3"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def _decode(data):
    for encoding in ("utf-8-sig", "cp1256"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", errors="replace")


def _html(data):
    parser = _HTMLText()
    parser.feed(_decode(data))
    return "".join(parser.parts)


def _member(archive, name):
    with archive.open(name) as f:
        data = f.read(30 * 1024 * 1024 + 1)
    if len(data) > 30 * 1024 * 1024:
        raise ValueError("File content is too large.")
    return data


def _xml(archive, name):
    return ElementTree.fromstring(_member(archive, name))


def _local(element):
    return element.tag.rsplit("}", 1)[-1]


def _paragraphs(root):
    lines = []
    for p in root.iter():
        if _local(p) == "p":
            lines.append("".join(t.text or "" for t in p.iter() if _local(t) == "t"))
    return "\n".join(line for line in lines if line.strip())


def _numbered(names):
    return sorted(names, key=lambda n: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", n)])


def _office(ext, data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()

        if ext == ".docx":
            return _paragraphs(_xml(z, "word/document.xml"))

        if ext == ".pptx":
            slides = _numbered(n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
            return "\n\n".join(f"[Slide {i}]\n{_paragraphs(_xml(z, n))}"
                               for i, n in enumerate(slides, 1))

        if ext == ".xlsx":
            shared = []
            if "xl/sharedStrings.xml" in names:
                shared = ["".join(t.text or "" for t in si.iter() if _local(t) == "t")
                          for si in _xml(z, "xl/sharedStrings.xml")]
            out = []
            sheets = _numbered(n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
            for i, name in enumerate(sheets, 1):
                out.append(f"[Sheet {i}]")
                for row in _xml(z, name).iter():
                    if _local(row) != "row":
                        continue
                    cells = []
                    for cell in row:
                        if cell.get("t") == "inlineStr":
                            value = "".join(t.text or "" for t in cell.iter() if _local(t) == "t")
                        else:
                            value = next((v.text or "" for v in cell if _local(v) == "v"), "")
                            if cell.get("t") == "s" and value:
                                value = shared[int(value)]
                        cells.append(value)
                    out.append(" | ".join(cells))
            return "\n".join(out)

        if ext == ".epub":
            pages = _numbered(n for n in names if n.lower().endswith((".xhtml", ".html", ".htm")))
            return "\n".join(_html(_member(z, n)) for n in pages)

        root = _xml(z, "content.xml")  # odt / odp / ods
        return "\n".join("".join(e.itertext()) for e in root.iter() if _local(e) in ("p", "h"))


def _data_url(mime, data):
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


def _large_pdf(name, data):
    """Send the text of a large PDF, or its first pages if it is scanned."""
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        raise ValueError(f"{name}: لقراءة ملفات PDF الكبيرة نفّذ: python -m pip install pypdf")

    try:
        pages = PdfReader(io.BytesIO(data)).pages
        total = len(pages)

        parts, size = [], 0
        for number, page in enumerate(pages, 1):
            part = (page.extract_text() or "").strip()
            parts.append(f"[Page {number}]\n{part}")
            size += len(part)
            if size >= MAX_TEXT_CHARS:
                break

        if size / len(parts) >= 200:  # enough real text on each page
            text = "\n\n".join(parts)
            if len(parts) < total or len(text) > MAX_TEXT_CHARS:
                name = f"{name} (first part only, {total} pages in total)"
            return {"name": name, "kind": "text", "content": text[:MAX_TEXT_CHARS]}

        count = max(1, min(total, total * MAX_PDF_SEND_BYTES // len(data)))
        while count:
            writer, output = PdfWriter(), io.BytesIO()
            for page in pages[:count]:
                writer.add_page(page)
            writer.write(output)
            if output.tell() <= MAX_PDF_SEND_BYTES:
                if count < total:
                    name = f"{name} (pages 1-{count} of {total})"
                return {"name": name, "kind": "pdf",
                        "content": _data_url("application/pdf", output.getvalue())}
            count //= 2
    except Exception:
        raise ValueError(f"{name}: تعذرت قراءة الملف، قد يكون تالفاً أو محمياً")

    raise ValueError(f"{name}: صفحاته كبيرة جداً، اضغط الملف ثم أعد رفعه")


def load_file(name, data):
    """Return {"name", "kind": text|image|pdf, "content"} or raise ValueError."""
    ext = Path(name).suffix.lower()

    if ext in OLD_OFFICE:
        raise ValueError(f"{name}: صيغة قديمة، احفظه بصيغة {OLD_OFFICE[ext]} أو PDF")
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"{name}: نوع الملف غير مدعوم")
    limit = MAX_PDF_BYTES if ext == ".pdf" else MAX_FILE_BYTES
    if len(data) > limit:
        raise ValueError(f"{name}: الملف أكبر من {limit // (1024 * 1024)}MB")

    if ext == ".pdf" and len(data) > MAX_PDF_SEND_BYTES:
        return _large_pdf(name, data)

    if ext in IMAGES or ext == ".pdf":
        mime = IMAGES.get(ext, "application/pdf")
        kind = "pdf" if ext == ".pdf" else "image"
        return {"name": name, "kind": kind, "content": _data_url(mime, data)}

    try:
        if ext in OFFICE:
            text = _office(ext, data)
        elif ext in HTML:
            text = _html(data)
        elif ext == ".ipynb":
            cells = json.loads(_decode(data)).get("cells", [])
            text = "\n\n".join("".join(c.get("source", "")) for c in cells)
        else:
            text = _decode(data)
    except Exception:
        raise ValueError(f"{name}: تعذرت قراءة الملف، قد يكون تالفاً")

    if not text.strip():
        raise ValueError(f"{name}: لم أجد نصاً داخل الملف، جرب حفظه PDF")
    return {"name": name, "kind": "text", "content": text[:MAX_TEXT_CHARS]}
