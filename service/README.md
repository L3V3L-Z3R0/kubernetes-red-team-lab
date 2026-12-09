# Report API

Kubernetes에서 배포와 상태 점검을 테스트하기 위해 새로 작성한 Flask 예제입니다. 가상의 보고서 세 건을 메모리에 두고 JSON으로 제공합니다. 데이터베이스나 외부 계정은 필요하지 않습니다.

## 로컬 실행

저장소 루트에서 Python 3.13으로 실행합니다.

```bash
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r service/requirements-dev.txt
python -m pytest -q service/tests
gunicorn --bind 127.0.0.1:8080 service.app:app
```

다른 터미널에서 `curl -i http://127.0.0.1:8080/reports/helm-rollout`을 실행하면 보고서 한 건과 `ETag` 헤더를 확인할 수 있습니다. 다음 요청의 `If-None-Match`에 같은 값을 보내면 내용이 그대로일 때 본문 없이 `304`를 반환합니다.

## API

| GET 경로 | 응답 |
| --- | --- |
| `/reports` | ID순으로 정렬한 `items`와 전체 건수 `total` |
| `/reports/<report_id>` | 보고서 한 건. 없는 ID는 `404` |
| `/healthz` | 프로세스가 요청에 응답하면 `200` |
| `/readyz` | 보고서가 있으면 `200`, 목록이 비어 있으면 `503` |

빈 목록을 주입한 테스트에서는 프로세스가 살아 있어도 트래픽을 받을 준비가 되지 않은 상태를 확인합니다. 중복 ID는 앱을 만들 때 거부합니다.

앱은 HTTP 메서드, 경로 패턴, 상태 코드, 처리 시간을 표준 출력에 한 줄씩 기록합니다. 정상 상태 점검은 생략합니다. 조회한 ID, 쿼리 문자열, 헤더는 앱 로그에 남기지 않습니다. 프록시를 추가하면 해당 프록시의 접근 로그 설정도 따로 확인해야 합니다.

## 컨테이너 실행

로컬 서버를 먼저 종료해 8080 포트를 비웁니다.

```bash
docker build -t report-api:0.1.0 service
docker run --rm --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=16m \
  -p 127.0.0.1:8080:8080 report-api:0.1.0
```

컨테이너는 UID와 GID를 모두 `10001`로 지정합니다. Gunicorn 워커가 임시 파일을 만들 수 있도록 `/tmp`에 쓰기 가능한 볼륨을 연결합니다. 예제에는 인증 기능이 없으므로 가상 데이터만 사용하세요.
