"""Exercise the original report screens and verify the downloaded files."""

from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from pypdf import PdfReader
import pytest


SERVICE = Path(__file__).resolve().parents[1] / "apps" / "internal-report-service"
SAMPLES = SERVICE / "sample_reports"
REPORTS = {
    "kubernetes_report.txt": "Kubernetes Operations",
    "network_report.txt": "Network Operations",
    "security_report.txt": "Security Review",
}


@pytest.fixture(scope="module")
def report_service():
    # Load the original app in place so Flask finds its templates and static assets.
    spec = spec_from_file_location("report_service", SERVICE / "app.py")
    module = module_from_spec(spec)
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(sys.modules, spec.name, module)
        spec.loader.exec_module(module)
        yield module


@pytest.fixture
def client(report_service, tmp_path):
    app = report_service.create_app(
        {"TESTING": True, "GENERATED_DIR": tmp_path.resolve() / "generated"}
    )
    return app.test_client()


def submit(client, filename, action):
    page = client.get(f"/reports/{filename}")
    assert page.status_code == 200
    path = f"/reports/{filename}/{action}"
    html = page.get_data(as_text=True)
    assert f'action="{path}"' in html
    field = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert field is not None
    return client.post(path, data={"csrf_token": field.group(1)})


def download(client, filename, action, extension):
    redirect = submit(client, filename, action)
    assert redirect.status_code == 303
    result = client.get(redirect.location)
    assert result.status_code == 200
    link = re.search(
        rf'href="(/download/{extension}/[^"]+)"', result.get_data(as_text=True)
    )
    assert link is not None
    path = link.group(1)
    assert path in client.get("/").get_data(as_text=True)
    with client.get(path) as response:
        assert response.status_code == 200
        assert response.mimetype == f"application/{extension}"
        assert response.headers["Content-Disposition"].startswith("attachment;")
        return response.data


def test_health_and_index(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_data(as_text=True) == "OK"
    index = client.get("/")
    assert index.status_code == 200
    for filename, title in REPORTS.items():
        assert filename in index.get_data(as_text=True)
        assert title in index.get_data(as_text=True)
    assert client.get("/static/style.css").mimetype == "text/css"


@pytest.mark.parametrize("filename", REPORTS)
def test_report_page_displays_source_text(client, filename):
    response = client.get(f"/reports/{filename}")
    assert response.status_code == 200
    assert (SAMPLES / filename).read_text(encoding="utf-8") in response.get_data(
        as_text=True
    )


@pytest.mark.parametrize("filename", REPORTS)
def test_pdf_preserves_title_and_report_text(client, filename):
    pdf = PdfReader(BytesIO(download(client, filename, "convert-pdf", "pdf")))
    assert pdf.metadata.title == REPORTS[filename]
    text = " ".join(page.extract_text() for page in pdf.pages)
    source = (SAMPLES / filename).read_text(encoding="utf-8")
    # The PDF renderer wraps lines to the page width.
    assert " ".join(source.split()) in " ".join(text.split())


@pytest.mark.parametrize("filename", REPORTS)
def test_zip_preserves_name_and_bytes(client, filename):
    with ZipFile(BytesIO(download(client, filename, "compress", "zip"))) as archive:
        assert archive.namelist() == [filename]
        assert archive.read(filename) == (SAMPLES / filename).read_bytes()


def custom_report_client(report_service, tmp_path, text, **config):
    (tmp_path / "network_report.txt").write_text(text, encoding="utf-8")
    app = report_service.create_app(
        {
            "TESTING": True,
            "REPORTS_DIR": tmp_path.resolve(),
            "GENERATED_DIR": tmp_path.resolve() / "generated",
            **config,
        }
    )
    return app.test_client()


def test_korean_display_and_zip_without_pdf_font(report_service, tmp_path):
    filename = "network_report.txt"
    text = "주간 네트워크 점검 기록"
    client = custom_report_client(report_service, tmp_path, text, REPORT_PDF_FONT=None)
    assert text in client.get(f"/reports/{filename}").get_data(as_text=True)
    pdf = submit(client, filename, "convert-pdf")
    assert pdf.status_code == 422
    assert "글꼴" in pdf.get_data(as_text=True)
    with ZipFile(BytesIO(download(client, filename, "compress", "zip"))) as archive:
        assert archive.read(filename).decode("utf-8") == text


@pytest.mark.parametrize("invalid_file", ["missing", "unreadable"])
def test_invalid_font_returns_an_explanation(report_service, tmp_path, invalid_file):
    font = tmp_path / "font.ttf"
    if invalid_file == "unreadable":
        font.write_bytes(b"not a font")
    client = custom_report_client(
        report_service, tmp_path, "월간 기록", REPORT_PDF_FONT=str(font)
    )
    response = submit(client, "network_report.txt", "convert-pdf")
    assert response.status_code == 422
    assert "글꼴" in response.get_data(as_text=True)
    assert not list((tmp_path / "generated/pdf").iterdir())


def test_latin_reports_keep_helvetica_without_loading_optional_font(report_service, tmp_path):
    client = custom_report_client(
        report_service, tmp_path, "Résumé", REPORT_PDF_FONT=str(tmp_path / "missing.ttf")
    )
    pdf = PdfReader(BytesIO(download(client, "network_report.txt", "convert-pdf", "pdf")))
    assert "Résumé" in pdf.pages[0].extract_text()
    assert {font["/BaseFont"] for font in pdf.pages[0]["/Resources"]["/Font"].values()} == {
        "/Helvetica",
        "/Helvetica-Bold",
    }


@pytest.fixture
def configured_font():
    path = os.environ.get("REPORT_PDF_FONT")
    if not path:
        pytest.skip("Set REPORT_PDF_FONT to a Korean TrueType font to run this test")
    assert Path(path).is_file(), "REPORT_PDF_FONT must point to a readable font"
    return path


def test_korean_pdf_round_trip(report_service, tmp_path, configured_font):
    body = "주간 네트워크 점검 기록\n서울 센터의 평균 응답 시간은 12 ms입니다."
    client = custom_report_client(report_service, tmp_path, body)
    pdf = PdfReader(BytesIO(download(client, "network_report.txt", "convert-pdf", "pdf")))
    text = pdf.pages[0].extract_text()
    assert all(line in text for line in body.splitlines())
    fonts = pdf.pages[0]["/Resources"]["/Font"].values()
    assert any(font["/Subtype"] == "/Type0" and "/ToUnicode" in font for font in fonts)


def test_missing_glyph_does_not_produce_a_partial_pdf(report_service, tmp_path, configured_font):
    # U+0378 is unassigned and absent from the Nanum Gothic character map.
    client = custom_report_client(report_service, tmp_path, "보고서 \u0378")
    response = submit(client, "network_report.txt", "convert-pdf")
    assert response.status_code == 422
    assert "표시할 수 없는 문자" in response.get_data(as_text=True)
    assert not list((tmp_path / "generated/pdf").iterdir())


def test_utf8_bom_and_mixed_line_endings_survive_display_pdf_and_zip(report_service, tmp_path):
    filename = "network_report.txt"
    client = custom_report_client(report_service, tmp_path, "", REPORT_PDF_FONT=None)
    source = b"\xef\xbb\xbfFirst line\rSecond line\r\nThird line\nLast line"
    (tmp_path / filename).write_bytes(source)
    expected = "First line\nSecond line\nThird line\nLast line"

    html = client.get(f"/reports/{filename}").get_data(as_text=True)
    assert expected in html
    assert "\ufeff" not in html
    pdf = PdfReader(BytesIO(download(client, filename, "convert-pdf", "pdf")))
    assert expected in pdf.pages[0].extract_text()
    with ZipFile(BytesIO(download(client, filename, "compress", "zip"))) as archive:
        assert archive.read(filename) == source


def test_multipage_pdf_preserves_literal_page_markers(report_service, tmp_path):
    # fpdf2 otherwise replaces a literal {nb} in report text with the page count.
    lines = [f"Entry {number:03d} contains {{nb}}" for number in range(100)]
    client = custom_report_client(report_service, tmp_path, "\n".join(lines))
    pdf = PdfReader(BytesIO(download(client, "network_report.txt", "convert-pdf", "pdf")))
    assert len(pdf.pages) > 1
    actual = [
        line
        for page in pdf.pages
        for line in page.extract_text().splitlines()
        if line.startswith("Entry ")
    ]
    assert actual == lines
