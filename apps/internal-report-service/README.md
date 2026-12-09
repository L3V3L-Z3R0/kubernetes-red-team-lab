# Internal Report Service

팀 프로젝트에서 만든 Flask 앱입니다. 브라우저에서 보고서를 읽고 PDF나 ZIP으로 내려받을 수 있습니다. 팀에서 사용한 화면 템플릿, 스타일시트, 예제 보고서와 HTTP 경로를 유지했습니다. 공개 버전에는 한글 PDF 변환과 [기능 테스트](../../tests/test_report_service.py)를 추가했습니다. 글꼴 확인에는 fontTools를 쓰고 컨테이너에 나눔고딕을 설치합니다.

## 로컬 실행

저장소 루트에서 Python 3.12로 실행합니다.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r apps/internal-report-service/requirements.txt
python -m flask --app apps/internal-report-service/app.py run --port 5000
```

[보고서 목록](http://127.0.0.1:5000/)에서 문서를 열고 **Convert to PDF** 또는 **Compress ZIP**을 선택합니다. 변환이 끝나면 다운로드 화면으로 이동합니다. 목록 아래에는 최근 생성한 파일이 최대 10개까지 표시됩니다.

## 컨테이너 실행

로컬 서버를 종료한 뒤 같은 포트로 컨테이너를 실행합니다.

```bash
docker build -t internal-report-service:local apps/internal-report-service
docker run --rm -p 127.0.0.1:5000:5000 internal-report-service:local
```

컨테이너는 UID와 GID가 모두 `10001`인 사용자로 실행됩니다. 변환 파일은 `/app/generated/pdf/`와 `/app/generated/zip/`에 저장됩니다. 위 명령으로 실행하면 컨테이너를 삭제할 때 파일도 사라집니다.

로그인 기능이 없는 실습용 앱입니다. 예제 데이터로만 사용하세요.

## 요청과 파일 처리

| 경로 | 동작 |
| --- | --- |
| `GET /` | 보고서 목록과 최근 생성 파일 표시 |
| `GET /reports/<filename>` | UTF-8 텍스트 본문 표시 |
| `POST /reports/<filename>/convert-pdf` | PDF 생성 후 결과 화면으로 이동 |
| `POST /reports/<filename>/compress` | 원본 텍스트를 ZIP으로 압축한 뒤 결과 화면으로 이동 |
| `GET /results/<file_type>/<filename>` | 파일명, 크기, 다운로드 링크 표시 |
| `GET /download/<file_type>/<filename>` | 파일 다운로드 |
| `GET /health` | 상태 확인용 문자열 `OK` 반환 |

[app.py](app.py)의 `REPORTS`에 등록한 [예제 파일](sample_reports/)만 읽습니다. 파일당 최대 크기는 256 KiB입니다. 변환 결과는 임시 파일에 먼저 쓴 다음 새 이름으로 옮깁니다. 같은 보고서를 다시 변환해도 이전 파일이 남습니다.

## 한글 PDF

기본 Helvetica로 출력할 수 있는 본문은 기존 서식을 그대로 씁니다. 한글처럼 추가 글꼴이 필요한 본문은 `REPORT_PDF_FONT`로 지정한 글꼴을 사용합니다. 제목과 파일 정보는 기존 글꼴로 유지합니다.

컨테이너는 Debian의 `fonts-nanum` 패키지를 설치하고 나눔고딕을 기본값으로 지정합니다. 로컬에서 한글 PDF를 만들려면 신뢰할 수 있는 TrueType 글꼴의 경로를 설정한 뒤 앱을 시작하세요. Debian에서 같은 패키지를 설치했다면 아래 경로를 쓸 수 있습니다.

```bash
export REPORT_PDF_FONT=/usr/share/fonts/truetype/nanum/NanumGothic.ttf
```

추가 글꼴이 필요한데 파일을 읽지 못하거나 본문에 해당 글꼴이 지원하지 않는 문자가 있으면 앱은 HTTP 422와 함께 사유를 표시합니다. 이때 PDF는 생성되지 않습니다. 화면 조회와 ZIP 저장은 글꼴 설정에 영향을 받지 않습니다.

## 테스트

위 가상 환경에서 실행합니다.

```bash
python -m pip install -r tests/requirements.txt
python -m pytest -q tests/test_report_service.py
```

테스트는 임시 폴더에서 세 보고서를 각각 변환합니다. PDF를 다시 열어 제목과 본문을 확인하고, ZIP을 풀어 원본과 파일명 및 바이트가 같은지 비교합니다.

`REPORT_PDF_FONT`를 지정하면 한글 PDF에서 본문을 다시 읽어 원문과 대조하고, 글꼴에 없는 문자가 들어왔을 때 파일을 남기지 않는지도 검사합니다. 환경 변수를 생략하면 이 두 테스트는 건너뜁니다.
