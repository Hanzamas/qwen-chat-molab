class Files:
    """Uploaded files -> text blocks for the prompt and media the model can see."""

    MAX_BYTES = 25 * 1024 * 1024
    MAX_TEXT = 200_000
    MAX_PDF_IMAGES = 12

    @staticmethod
    def _mod(module, package):
        import importlib
        try:
            return importlib.import_module(module)
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", f"{package}=={CFG.PIP_PINS.get(package, '')}"
                            if package in CFG.PIP_PINS else package], check=True, capture_output=True)
            importlib.invalidate_caches()
            return importlib.import_module(module)

    IMAGE_OK = ("image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif")

    @classmethod
    def _upto(cls, parts):
        """Text of the pieces a reader yields, read only until it is past MAX_TEXT: a huge sheet or PDF is not read
        into memory in full just to be cut afterwards (the block is cut at MAX_TEXT and marked as cut)."""
        out, n = [], 0
        for p in parts:
            p = "" if p is None else str(p)
            out.append(p)
            n += len(p) + 1
            if n > cls.MAX_TEXT:
                break
        return "\n".join(out)

    @staticmethod
    def _text(data):
        if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
            try:
                return data.decode("utf-16")
            except UnicodeDecodeError:
                return None
        if b"\x00" in data[:4096]:
            return None
        for enc in ("utf-8-sig", "cp1252"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                pass
        return data.decode("latin-1")

    @classmethod
    def process(cls, files):
        texts, media, notes = [], [], []
        for f in files or []:
            name = str(f.get("name") or "file")
            mime = str(f.get("mime") or "").lower()
            ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
            try:
                data = base64.b64decode(f.get("b64") or "")
            except ValueError:
                notes.append(f"{name}: corrupt data")
                continue
            if len(data) > cls.MAX_BYTES:
                notes.append(f"{name}: larger than 25 MB, skipped")
                continue
            try:
                if mime.startswith("image/"):
                    if mime not in cls.IMAGE_OK:
                        # HEIC, BMP, TIFF...: convert to PNG, or the server would fail on every later turn
                        try:
                            fitz = cls._mod("fitz", "pymupdf")
                            data, mime = fitz.Pixmap(data).tobytes("png"), "image/png"
                        except Exception:
                            notes.append(f"{name}: image format {mime} is not supported (use PNG/JPEG/WebP)")
                            continue
                    media.append({"kind": "image", "mime": mime, "name": name, "data": data})
                elif mime.startswith("video/"):
                    media.append({"kind": "video", "mime": mime, "name": name, "data": data})
                elif mime.startswith("audio/"):
                    notes.append(f"{name}: audio is not supported")
                elif ext == "pdf" or mime == "application/pdf":
                    pypdf = cls._mod("pypdf", "pypdf")
                    reader = pypdf.PdfReader(io.BytesIO(data))
                    texts.append((name, cls._upto(f"--- halaman {i + 1} ---\n{p.extract_text() or ''}\n"
                                                  for i, p in enumerate(reader.pages))))
                    fitz = cls._mod("fitz", "pymupdf")
                    doc = fitz.open(stream=data, filetype="pdf")
                    for i, page in enumerate(doc):
                        if i >= cls.MAX_PDF_IMAGES:
                            notes.append(f"{name}: images only for the first {cls.MAX_PDF_IMAGES} pages")
                            break
                        media.append({"kind": "image", "mime": "image/png", "name": f"{name} p. {i + 1}",
                                      "data": page.get_pixmap(dpi=110).tobytes("png")})
                elif ext == "docx":
                    docx = cls._mod("docx", "python-docx")
                    d = docx.Document(io.BytesIO(data))

                    def docx_parts():
                        yield from (p.text for p in d.paragraphs)
                        for t in d.tables:
                            yield from (" | ".join(c.text for c in row.cells) for row in t.rows)
                    texts.append((name, cls._upto(docx_parts())))
                elif ext in ("xlsx", "xlsm"):
                    openpyxl = cls._mod("openpyxl", "openpyxl")
                    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)

                    def sheet_rows():  # read_only streams the rows: only those before the cap are read
                        for ws in wb.worksheets:
                            yield f"--- sheet {ws.title} ---"
                            yield from (",".join("" if v is None else str(v) for v in row)
                                        for row in ws.iter_rows(values_only=True))
                    try:
                        texts.append((name, cls._upto(sheet_rows())))
                    finally:
                        if hasattr(wb, "close"):
                            wb.close()
                elif ext == "pptx":
                    pptx = cls._mod("pptx", "python-pptx")
                    prs = pptx.Presentation(io.BytesIO(data))

                    def slide_parts():
                        for i, slide in enumerate(prs.slides, 1):
                            yield f"--- slide {i} ---"
                            yield from (sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
                    texts.append((name, cls._upto(slide_parts())))
                elif ext == "zip":
                    def zip_parts(z):
                        for info in z.infolist()[:200]:
                            yield f"- {info.filename} ({info.file_size} byte)"
                            if not info.is_dir() and info.file_size < 200_000:
                                t = cls._text(z.read(info))
                                if t:
                                    yield f"```\n{t[:20000]}\n```"
                    with zipfile.ZipFile(io.BytesIO(data)) as z:
                        texts.append((name, cls._upto(zip_parts(z))))
                else:
                    t = cls._text(data)
                    if t is None:
                        notes.append(f"{name}: binary file is not supported")
                    else:
                        texts.append((name, t))
            except Exception as e:
                notes.append(f"{name}: could not be read ({type(e).__name__}: {str(e)[:120]})")
        blocks = [f"[Attachment: {n}]\n```\n{t[:cls.MAX_TEXT]}\n```" + ("\n(cut)" if len(t) > cls.MAX_TEXT else "")
                  for n, t in texts]
        return blocks, media, notes
