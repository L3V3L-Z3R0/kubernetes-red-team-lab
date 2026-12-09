# 공개 코드 테스트

[GitHub Actions 실행 기록](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/actions/workflows/verify.yml)에서 커밋별 결과를 볼 수 있습니다. 로컬에서는 저장소 루트에서 필요한 작업만 실행하면 됩니다.

| 명령 | 준비할 도구 | 검사 내용 |
| --- | --- | --- |
| `make test` | Python 3.12, Helm | 문서 변환, 앱 매니페스트, Helm 출력, 감사 정책과 Falco 설정 |
| `make falco` | Helm | 의존 차트 다운로드, 팀 설정을 적용한 렌더링 |
| `make terraform` | Terraform | 포맷, 초기화, 구성 검증, 모의 AWS 환경에서 IAM 역할 이름 확인 |
| `make rollout` | Docker, kind, kubectl, Helm, Python 3, curl, diff | 임시 클러스터에 보고서 앱 배포, 별도 예제 앱의 Helm 롤백 |

CI에서는 [설치 스크립트](../scripts/ci-tools.sh)로 Helm 4.3.3, kind 0.33.0, Terraform 1.17.3을 사용합니다. 차트, Terraform 모듈, 컨테이너 이미지를 처음 받을 때는 인터넷 연결이 필요합니다.

## 문서 변환과 설정 검사

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r apps/internal-report-service/requirements.txt -r tests/requirements.txt
make test
```

[앱 테스트](../tests/test_report_service.py)는 Flask에 요청을 보내 내려받은 PDF에서 본문을 다시 읽고, ZIP 안의 파일을 원본과 바이트 단위로 비교합니다. UTF-8 BOM, 서로 다른 줄바꿈, 여러 페이지에 걸친 본문도 검사합니다.

한글 PDF 검사에는 [나눔고딕 경로 설정](../apps/internal-report-service/README.md)이 필요합니다. `REPORT_PDF_FONT`를 생략하면 글꼴에 의존하는 두 검사를 건너뜁니다. CI는 글꼴을 설치해 두 검사도 실행합니다.

## 클러스터에서 롤백 확인

[배포 스크립트](../scripts/rollout.sh)는 임시 kubeconfig를 만들고 일회용 kind 클러스터를 띄웁니다. 보고서 앱의 Docker 이미지를 빌드해 노드에 넣고, 배포 후 `/health` 응답과 목록의 예제 파일명을 검사합니다.

이어서 [팀의 Helm 실습](experiments/helm-hello-kubeadm.md)에 사용한 `hello-kubeadm`을 설치합니다.

![Helm 리비전 1, 2, 3에서 준비된 복제본이 각각 2개, 3개, 2개인지 확인](rollout.svg)

1. 각 단계에서 Helm 리비전, 배포 상태, 준비된 복제본 수를 확인합니다.
2. Service를 대상으로 포트 포워딩을 열고 `/hostname`에 응답한 파드 이름을 읽습니다.
3. EndpointSlice에서 준비된 파드 수를 세고, 응답한 파드가 그 목록에 있는지 확인합니다.
4. 롤백 후 `helm get manifest`로 리비전 1과 3을 비교합니다. 두 매니페스트가 다르면 검사가 실패합니다.

GitHub Actions의 실행 요약에는 리비전별 파드 수와 응답한 파드 이름이 남습니다. 스크립트가 끝나면 임시 클러스터를 삭제합니다. 로컬 Docker에는 `internal-report-service:local` 이미지가 남습니다.

## 별도 확인이 필요한 항목

- 포트 포워딩 검사는 한 파드의 응답을 확인합니다. 클러스터 내부의 부하 분산이나 외부 접속은 시험하지 않습니다.
- [Terraform 테스트](../infrastructure/terraform/eks/tests/config.tftest.hcl)는 AWS 공급자와 모듈 출력을 대체합니다. 실제 AWS 리소스는 생성하지 않습니다.
- Argo CD 동기화, 노드의 Falco 이벤트 수집, API 서버 감사 기록은 대상 환경에서 확인해야 합니다. [팀 실습 결과](red-team.md)에 있는 이벤트 건수와 Kyverno 응답은 프로젝트 당시의 기록입니다.
- [GHCR 이미지 게시](../.github/workflows/internal-report-service-image.yaml)는 수동으로 실행합니다.
