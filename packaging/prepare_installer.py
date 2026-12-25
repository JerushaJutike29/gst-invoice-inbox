from pathlib import Path

root = Path.cwd()

# ---------- OCR CONFIGURATION ----------
ocr_path = root / "backend/app/services/ocr_extractor.py"
ocr = ocr_path.read_text(encoding="utf-8-sig")

old_ocr = '''pytesseract.pytesseract.tesseract_cmd = (
    r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe"
)'''

new_ocr = '''import sys
import os

if getattr(sys, "frozen", False):
    application_dir = Path(sys._MEIPASS)
    tesseract_dir = application_dir / "Tesseract-OCR"
else:
    application_dir = Path(__file__).resolve().parents[3]
    tesseract_dir = application_dir / "packaging" / "Tesseract-OCR"

bundled_tesseract = tesseract_dir / "tesseract.exe"

if bundled_tesseract.exists():
    pytesseract.pytesseract.tesseract_cmd = str(bundled_tesseract)
    os.environ["TESSDATA_PREFIX"] = str(tesseract_dir / "tessdata")
else:
    pytesseract.pytesseract.tesseract_cmd = (
        r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe"
    )'''

if old_ocr in ocr:
    ocr = ocr.replace(old_ocr, new_ocr, 1)
elif "bundled_tesseract" not in ocr:
    raise SystemExit("STOP: Could not locate the original Tesseract configuration.")

ocr_path.write_text(ocr, encoding="utf-8")
print("OCR configuration updated.")

# ---------- MAIN.PY ----------
main_path = root / "backend/app/main.py"
main = main_path.read_text(encoding="utf-8-sig")

imports = '''import os
import sys
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
'''

if "from fastapi.responses import FileResponse" not in main:
    main = main.replace("import logging\n", "import logging\n" + imports, 1)

old_upload = '''PROJECT_ROOT = Path(__file__).resolve().parents[2]

UPLOAD_FOLDER = PROJECT_ROOT / "sample_data" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)'''

new_upload = '''PROJECT_ROOT = Path(__file__).resolve().parents[2]

data_dir = os.environ.get("GST_INVOICE_DATA_DIR")

if data_dir:
    UPLOAD_FOLDER = Path(data_dir) / "uploads"
else:
    UPLOAD_FOLDER = PROJECT_ROOT / "sample_data" / "uploads"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)'''

if old_upload in main:
    main = main.replace(old_upload, new_upload, 1)
elif "UPLOAD_FOLDER = Path(data_dir) / \"uploads\"" not in main:
    raise SystemExit("STOP: Could not locate the original upload-folder configuration.")

frontend_marker = "# FRONTEND STATIC FILES"

if frontend_marker not in main:
    frontend_code = '''

# --------------------------------------------------
# FRONTEND STATIC FILES
# --------------------------------------------------

if getattr(sys, "frozen", False):
    FRONTEND_DIST = Path(sys._MEIPASS) / "frontend_dist"
else:
    FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

if FRONTEND_DIST.exists():
    assets_folder = FRONTEND_DIST / "assets"

    if assets_folder.exists():
        app.mount(
            "/assets",
            StaticFiles(directory=str(assets_folder)),
            name="assets"
        )

    @app.get("/", include_in_schema=False)
    async def frontend_home():
        return FileResponse(FRONTEND_DIST / "index.html")

    @app.get("/{frontend_path:path}", include_in_schema=False)
    async def frontend_fallback(frontend_path: str):
        requested_file = FRONTEND_DIST / frontend_path

        if requested_file.is_file():
            return FileResponse(requested_file)

        return FileResponse(FRONTEND_DIST / "index.html")
'''
    main = main.rstrip() + "\n" + frontend_code

main_path.write_text(main, encoding="utf-8")
print("Main application updated.")
