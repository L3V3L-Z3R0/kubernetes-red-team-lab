"""Internal report browsing and conversion, without shell commands or a database."""

from datetime import datetime, timezone
from io import BytesIO
import os
from pathlib import Path
import re
import secrets
from tempfile import NamedTemporaryFile
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from flask import Flask, abort, redirect, render_template, request, send_file, session, url_for
from fontTools.ttLib import TTFont, TTLibError
from fpdf import FPDF
from werkzeug.exceptions import HTTPException


BASE_DIR = Path(__file__).resolve().parent
MAX_REPORT_BYTES = 256 * 1024
REPORTS = {
    "security_report.txt": {"title": "Security Review", "description": "계정 관리, 보안 점검 및 후속 조치 보고서"},
    "network_report.txt": {"title": "Network Operations", "description": "네트워크 가용성, 성능 및 유지보수 보고서"},
    "kubernetes_report.txt": {"title": "Kubernetes Operations", "description": "워크로드 상태, 용량 및 운영 점검 보고서"},
}
MIME_TYPES = {"pdf": "application/pdf", "zip": "application/zip"}
ARTIFACT_NAME = re.compile(
    r"(?P<stem>" + "|".join(re.escape(Path(name).stem) for name in REPORTS)
    + r")-[0-9a-f]{32}\.(?P<kind>pdf|zip)"
)


def checked_directory(directory):
    """Reject a symlink anywhere in the configured storage directory path."""
    try:
        if directory.resolve(strict=True) == directory and directory.is_dir():
            return directory
    except (OSError, RuntimeError):
        pass
    abort(503, description="파일 저장 디렉터리를 사용할 수 없습니다.")


def checked_file(directory, filename):
    directory = checked_directory(directory)
    path = directory / filename
    try:
        if path.resolve(strict=True) == path and path.is_file():
            return path
    except (OSError, RuntimeError):
        pass
    abort(404, description="요청한 파일이 없거나 허용되지 않은 파일입니다.")


def report_path(app, filename):
    # Validate before any path is assembled. Unknown names are never normalized.
    if filename not in REPORTS:
        abort(404, description="등록되지 않은 보고서입니다.")
    return checked_file(app.config["REPORTS_DIR"], filename)


def read_report(app, filename):
    with report_path(app, filename).open("rb") as report:
        content = report.read(MAX_REPORT_BYTES + 1)
    if len(content) > MAX_REPORT_BYTES:
        abort(413, description="보고서는 최대 256 KiB까지 처리할 수 있습니다.")
    return content


def decode_report(content):
    try:
        # Normalize display text only. ZIP downloads retain the original bytes.
        return content.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError:
        abort(422, description="보고서는 UTF-8 텍스트 형식이어야 합니다.")


def artifact_path(app, file_type, filename):
    match = ARTIFACT_NAME.fullmatch(filename)
    if file_type not in MIME_TYPES or match is None or match["kind"] != file_type:
        abort(404, description="허용되지 않은 결과 파일입니다.")
    return checked_file(app.config["GENERATED_DIR"] / file_type, filename)


def save_artifact(app, filename, file_type, content):
    """Publish complete output atomically; users never choose a destination."""
    directory = checked_directory(app.config["GENERATED_DIR"] / file_type)
    output_name = f"{Path(filename).stem}-{uuid4().hex}.{file_type}"
    temporary = None
    try:
        with NamedTemporaryFile(dir=directory, prefix=".pending-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        os.replace(temporary, directory / output_name)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return output_name


def report_body_font(pdf, text, font_path):
    # Keep the original built-in font for reports it can render.
    try:
        text.encode("cp1252")
        return "Helvetica"
    except UnicodeEncodeError:
        pass

    if not font_path:
        abort(422, description="이 문서에는 추가 글꼴이 필요합니다. REPORT_PDF_FONT를 설정하세요.")
    try:
        with TTFont(font_path, lazy=True) as font:
            cmap = font.getBestCmap() or {}
            required = set(text) - {"\r", "\n"}
            if any(cmap.get(ord(char), ".notdef") == ".notdef" for char in required):
                abort(422, description="설정한 글꼴로 표시할 수 없는 문자가 있습니다.")
        pdf.add_font("ReportBody", fname=font_path)
    except (OSError, TTLibError, ValueError):
        abort(422, description="PDF 글꼴 파일을 읽을 수 없습니다. REPORT_PDF_FONT를 확인하세요.")
    return "ReportBody"


def make_pdf(filename, content, font_path=None):
    text = decode_report(content).replace("\t", "    ")
    if any(ord(char) < 32 and char not in "\n\r" for char in text):
        abort(422, description="PDF로 변환할 수 없는 제어 문자가 포함되어 있습니다.")
    pdf = FPDF(format="A4")
    # A report may contain the literal text "{nb}", fpdf2's page-count alias.
    pdf.alias_nb_pages(None)
    pdf.core_fonts_encoding = "cp1252"
    body_font = report_body_font(pdf, text, font_path)
    pdf.set_margins(18, 18, 18)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_title(REPORTS[filename]["title"])
    pdf.set_author("Internal Report Management Service")
    pdf.add_page()
    pdf.set_font("Helvetica", style="B", size=18)
    pdf.set_text_color(28, 48, 75)
    pdf.multi_cell(0, 10, REPORTS[filename]["title"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=9)
    pdf.set_text_color(90, 105, 122)
    pdf.multi_cell(0, 6, f"Source: {filename}\nGenerated: {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S UTC}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)
    pdf.set_font(body_font, size=11)
    pdf.set_text_color(35, 45, 60)
    # Plain text only: do not parse HTML, load URLs, or execute report contents.
    pdf.multi_cell(0, 6, text=text, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        REPORT_PDF_FONT=os.environ.get("REPORT_PDF_FONT"),
        REPORTS_DIR=BASE_DIR / "sample_reports",
        GENERATED_DIR=BASE_DIR / "generated",
        MAX_CONTENT_LENGTH=8 * 1024,
        MAX_FORM_MEMORY_SIZE=8 * 1024,
        MAX_FORM_PARTS=4,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)
    for file_type in MIME_TYPES:
        directory = app.config["GENERATED_DIR"] / file_type
        if directory.resolve() != directory:
            raise RuntimeError("Generated storage must not use symlinks.")
        directory.mkdir(parents=True, exist_ok=True)

    @app.context_processor
    def template_context():
        def csrf_token():
            if "csrf_token" not in session:
                session["csrf_token"] = secrets.token_hex(32)
            return session["csrf_token"]
        return {"csrf_token": csrf_token}

    @app.template_filter("file_size")
    def file_size(size):
        return f"{size:,} B" if size < 1024 else f"{size / 1024:,.1f} KiB"

    @app.template_filter("utc_time")
    def utc_time(timestamp):
        return datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    @app.before_request
    def validate_conversion_request():
        if request.method != "POST":
            return
        if request.args or request.mimetype != "application/x-www-form-urlencoded":
            abort(400, description="화면의 실행 버튼을 사용하세요. 추가 파라미터나 파일 업로드는 허용하지 않습니다.")
        if set(request.form) != {"csrf_token"} or len(request.form.getlist("csrf_token")) != 1:
            abort(400, description="허용되지 않은 요청 항목입니다.")
        supplied = request.form["csrf_token"]
        expected = session.get("csrf_token")
        if not expected or not secrets.compare_digest(supplied.encode(), expected.encode()):
            abort(400, description="요청 확인에 실패했습니다. 페이지를 새로고침한 뒤 다시 실행하세요.")

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; script-src 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        messages = {404: "요청한 페이지 또는 파일을 찾을 수 없습니다.", 405: "허용되지 않은 요청 방식입니다.", 413: "요청 또는 보고서의 허용 크기를 초과했습니다."}
        message = error.description if error.code in {400, 422, 503} else messages.get(error.code, "요청을 처리하지 못했습니다.")
        response = error.get_response()
        response.set_data(render_template("error.html", status=error.code, message=message))
        response.content_type = "text/html; charset=utf-8"
        return response

    @app.errorhandler(OSError)
    def storage_error(error):
        app.logger.error("Report storage operation failed (%s).", type(error).__name__)
        return render_template("error.html", status=503, message="파일을 읽거나 저장하지 못했습니다. 저장 공간과 디렉터리 권한을 확인하세요."), 503

    @app.get("/")
    def index():
        reports = []
        for filename, info in REPORTS.items():
            try:
                size = report_path(app, filename).stat().st_size
            except HTTPException as error:
                if error.code != 404:
                    raise
                size = None
            reports.append({"filename": filename, **info, "size": size})
        recent = []
        for file_type in MIME_TYPES:
            directory = checked_directory(app.config["GENERATED_DIR"] / file_type)
            for entry in directory.iterdir():
                match = ARTIFACT_NAME.fullmatch(entry.name)
                if match is None or match["kind"] != file_type:
                    continue
                try:
                    details = artifact_path(app, file_type, entry.name).stat()
                except HTTPException as error:
                    if error.code != 404:
                        raise
                    continue
                recent.append({"filename": entry.name, "file_type": file_type, "size": details.st_size, "created": details.st_mtime})
        recent.sort(key=lambda item: item["created"], reverse=True)
        return render_template("index.html", reports=reports, recent=recent[:10])

    @app.get("/reports/<filename>")
    def report(filename):
        content = read_report(app, filename)
        return render_template("report.html", filename=filename, info=REPORTS[filename], content=decode_report(content), size=len(content))

    @app.post("/reports/<filename>/convert-pdf")
    def convert_pdf(filename):
        content = make_pdf(filename, read_report(app, filename), app.config["REPORT_PDF_FONT"])
        output = save_artifact(app, filename, "pdf", content)
        return redirect(url_for("result", file_type="pdf", filename=output), code=303)

    @app.post("/reports/<filename>/compress")
    def compress(filename):
        content = read_report(app, filename)
        buffer = BytesIO()
        with ZipFile(buffer, mode="w", compression=ZIP_DEFLATED) as archive:
            archive.writestr(filename, content)
        output = save_artifact(app, filename, "zip", buffer.getvalue())
        return redirect(url_for("result", file_type="zip", filename=output), code=303)

    @app.get("/results/<file_type>/<filename>")
    def result(file_type, filename):
        path = artifact_path(app, file_type, filename)
        return render_template("result.html", filename=filename, file_type=file_type, size=path.stat().st_size)

    @app.get("/download/<file_type>/<filename>")
    def download(file_type, filename):
        path = artifact_path(app, file_type, filename)
        return send_file(path, mimetype=MIME_TYPES[file_type], as_attachment=True, download_name=filename)

    @app.get("/health")
    def health():
        return "OK", 200, {"Content-Type": "text/plain; charset=utf-8"}

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
