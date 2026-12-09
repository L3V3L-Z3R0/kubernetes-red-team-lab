# 로컬 테스트와 CI

[GitHub Actions](../.github/workflows/verify.yml)에서 아래 네 작업을 실행합니다. 저장소 루트가 기준입니다.

| 명령 | 필요한 도구 | 검사 내용 |
| --- | --- | --- |
| `make test` | Python 3.12, Helm | 문서 변환, 앱 배포 설정, Helm 출력, 감사 정책과 Falco 설정 |
| `make falco` | Helm | 고정한 의존 차트를 내려받아 팀 설정으로 검사하고 렌더링 |
| `make terraform` | Terraform | 포맷, 초기화, 구성 검증, 모의 AWS 환경에서 역할 이름 확인 |
| `make rollout` | Docker, kind, kubectl, Helm, Python 3, curl | 임시 클러스터에서 보고서 앱 응답과 Helm 배포 이력 확인 |

## Python 환경

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r apps/internal-report-service/requirements.txt -r tests/requirements.txt
make test
```

한글 PDF 검사 두 건은 `REPORT_PDF_FONT`가 필요합니다. [글꼴 설정](../apps/internal-report-service/README.md)을 참고하세요. CI에서는 나눔고딕을 설치해 두 검사도 실행합니다.

## kind 배포 확인

[스크립트](../scripts/rollout.sh)는 별도 kubeconfig와 일회용 클러스터를 사용합니다. 먼저 보고서 서비스의 Docker 이미지를 빌드하고 노드에 적재합니다. 배포가 끝나면 `/health` 응답과 목록의 예제 파일명을 확인합니다.

이어서 [팀의 Helm 실습](experiments/helm-hello-kubeadm.md)을 반복합니다. 각 단계에서 마지막 리비전과 배포 상태, 준비된 복제본 수를 확인합니다. Service를 통해 `/hostname`에 요청하고 응답에 나온 파드가 준비 상태인지도 검사합니다.

![설치, 확장, 롤백 때의 리비전과 준비된 파드 수](rollout.svg)

스크립트가 끝나면 임시 클러스터를 삭제합니다. 로컬 Docker에 빌드한 `internal-report-service:local` 이미지는 남습니다.

## 검증 범위

[팀의 레드팀 실습 결과](red-team.md)에 나온 Falco 이벤트 수와 Kyverno 적용 전후 응답은 당시 실습 환경에서 기록했습니다. 위 네 작업에는 해당 시나리오 재실행이 포함되지 않습니다.

`Verify` 워크플로는 AWS 리소스를 만들거나 이미지를 게시하지 않습니다. GHCR 게시는 별도 수동 워크플로에서 실행합니다. Argo CD 동기화, 실제 커널에서의 Falco 이벤트 수집, API 서버 감사 로그 기록은 대상 환경에서 확인해야 합니다. 팀이 기존 클러스터에서 겪은 문제는 [Falco 배포 기록](reports/falco-gitops-troubleshooting-report.md)에 있습니다.
