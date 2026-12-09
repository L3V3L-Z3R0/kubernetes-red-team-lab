# Kubernetes Security Engineering

[![Verify](https://github.com/L3V3L-Z3R0/kubernetes-security-engineering/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/L3V3L-Z3R0/kubernetes-security-engineering/actions/workflows/verify.yml)

Flask API를 Kubernetes에 배포하고, 권한 설정과 롤백 결과를 코드로 검증합니다. 로컬 테스트에는 AWS 계정이 필요 없습니다.

AWS에서 진행한 팀 프로젝트를 바탕으로 공개용 코드를 새로 작성했습니다. 원 프로젝트에서 맡은 작업과 팀이 겪은 문제는 [프로젝트 기록](docs/engineering-notes.md)에 정리했습니다. 예제는 가상 데이터로 실행됩니다.

## 배포와 롤백

![Helm 설치 후 준비된 파드 2개, 확장 후 3개, 롤백 후 2개. 각 단계에서 API 응답을 검사합니다.](docs/rollout.svg)

[통합 테스트](scripts/rollout.sh)는 임시 kind 클러스터에서 파드를 2개로 시작해 3개로 늘린 뒤 첫 설정으로 돌아갑니다. 롤백하면 설정은 처음과 같아지고 Helm 이력에는 리비전 3이 생깁니다. 각 단계에서 준비된 파드 수와 리비전을 확인하고 `GET /reports`로 데이터가 그대로 조회되는지 검사합니다.

## 코드

| 구성 | 구현과 검증 |
| --- | --- |
| [Flask API](service/README.md) | 조건부 GET, 준비 상태 확인, 요청 경로의 민감한 값을 제외한 로그 |
| [Helm 차트](charts/report-api/README.md) | 전용 서비스 계정, 읽기 전용 루트 파일 시스템, 리소스 제한, 값 검증 |
| [Kyverno 정책](policy/README.md) | 서비스 계정 토큰 자동 마운트 설정을 검사하고 실제 차트가 정책 대상에 들어오는지 확인 |
| [Argo CD](gitops/README.md) | AppProject의 허용 범위와 차트가 생성하는 리소스를 대조 |
| [Terraform](infra/eks-logs/README.md) | EKS 제어 영역 로그의 보관 기간과 삭제 동작을 모의 AWS 공급자로 검사 |

## 빠른 시작

Python 3.13, Helm 4, Make가 필요합니다. 저장소 루트에서 실행하세요.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r service/requirements-dev.txt -r tests/requirements.txt
make test
```

API를 직접 확인하려면 가상 환경에서 아래 명령으로 서버를 실행합니다.

```sh
gunicorn --bind 127.0.0.1:8080 service.app:app
```

다른 터미널에서 `curl -i http://127.0.0.1:8080/reports/helm-rollout`을 실행하면 보고서 한 건과 `ETag` 헤더가 반환됩니다.

## 테스트

| 명령 | 필요한 도구 | 확인 범위 |
| --- | --- | --- |
| `make test` | Python, Helm | API, 차트 렌더링, Argo CD 설정 |
| `make policy` | Python, Helm, Kyverno CLI | 정책 판정과 적용 대상 |
| `make terraform` | Terraform | 형식, 구성, 모의 실행 계획 |
| `make verify` | 위 세 항목의 도구 | 클러스터 없이 실행하는 전체 검사 |
| `make rollout` | Docker, kind, kubectl, Helm, Python, curl | 컨테이너 빌드, 설치, 확장, 롤백, API 응답 |

`make rollout`은 로컬에 `report-api:0.1.0` 이미지를 빌드합니다. 별도 kubeconfig를 사용하고 종료할 때 테스트 클러스터를 삭제합니다. 처음 실행할 때 의존성과 이미지를 다운로드합니다.

[GitHub Actions](.github/workflows/verify.yml)에서 같은 검사를 실행합니다. 실제 AWS 로그 수집, Argo CD 동기화, Kyverno의 클러스터 내 요청 처리는 CI 범위 밖입니다.

## 기술 기록

- [팀 프로젝트에서 맡은 작업과 공개 예제의 범위](docs/engineering-notes.md)
- [Falco 배포 장애를 추적한 과정](docs/falco-rollout.md)
- [배포 결과와 정책 검사 결과를 읽는 방법](docs/verification.md)
