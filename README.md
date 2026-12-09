# Kubernetes Red Team Lab

[![공개 코드 검증](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/actions/workflows/verify.yml)

Kubernetes에서 애플리케이션의 업무 권한을 벗어난 요청이 클러스터와 AWS 자원에 어떤 영향을 주는지 확인한 레드팀 프로젝트입니다. 팀은 독립된 환경 세 곳에서 **발견사항 11건**을 기록했습니다. 보고서 서비스에서는 Kyverno 적용 전후를 비교해 변경 요청 두 건이 차단되고 정상 조회가 유지되는 것까지 확인했습니다.

[시나리오 상세](docs/red-team.md) / [관측 데이터](docs/evidence/) / [코드와 기여 범위](docs/engineering-notes.md) / [로컬 검증](docs/verification.md)

## 실습 환경 구성

![보고서 서비스는 EC2 세 대의 kubeadm 환경에서 Falco, Kubernetes Audit, Kyverno를 사용했다. ModelGate는 Gitea와 Argo CD를 쓰는 EKS 환경이며 Webhook은 비공개 EC2와 S3를 포함하는 별도 EKS 환경이다.](docs/lab-architecture.svg)

각 열은 한 실습 환경에 속한 서비스와 관련 자원을 묶어 보여 줍니다. ModelGate와 Webhook은 서로 다른 EKS 클러스터에서 운영했습니다.

## 시나리오별 결과

| 환경 | 실제로 확인한 영향 | 검증 범위 |
| --- | --- | --- |
| [01 내부 보고서](docs/red-team.md#1-내부-보고서-서비스) | 지정한 Kubernetes Secret 조회 | 감사 로그 대조, 정책 적용 후 재시험 |
| [02 ModelGate](docs/red-team.md#2-modelgate-모델-검증-서비스) | 전용 노드에서 고정 작업이 root로 실행됨. 지정 EC2 태그 변경 | 해당 작업의 실행 신원과 자원의 최종 상태 확인 |
| [03 Webhook](docs/red-team.md#3-webhook-연동-서비스) | 지정 Secret 조회, 비공개 EC2 접속, 업무 범위 밖의 S3 객체 읽기 | 제한 사용자와 지정 객체에 한정 |

![팀 평가 결과. 보고서 서비스 High 2건, ModelGate High 4건, Webhook High 4건과 Medium 1건. 외부 훈련의 20개 항목은 별도 집계했다.](docs/scenario-results.svg)

심각도는 팀이 각 환경에서 확인한 영향을 기준으로 분류했습니다. ModelGate와 Webhook은 개선 권고까지 진행했으며 조치 후 재시험은 남아 있습니다. [환경별 집계표 보기](docs/evidence/findings.csv)

## 보고서 서비스에서 확인한 정책 효과

Falco에서 관측한 이벤트를 Kubernetes 감사 기록과 대조했습니다. 평상시 비교 구간에는 세 종류의 이벤트가 모두 0건이었습니다. 실습 구간에는 토큰 파일 접근 2건, API 통신 3건, Python 실행 2건이 기록됐습니다. 실제 요청 주체와 조회 대상은 감사 기록에서 확인했습니다.

워크로드 실행 신원을 제한하는 Kyverno 정책을 적용한 뒤 세 요청의 응답을 비교했습니다.

| 요청 | 적용 전 | 적용 후 |
| --- | --- | --- |
| 허용 범위 밖의 Pod 생성 | 허용 | **거부** `HTTP 400` |
| 허용 범위 밖의 Deployment 변경 | 허용 | **거부** `HTTP 400` |
| 정상 Deployment 조회 | 허용 | **허용** `HTTP 200` |

[이벤트 집계](docs/evidence/falco-events.csv)와 [정책 응답](docs/evidence/kyverno-results.csv)은 실습 당시 기록을 표로 옮긴 자료입니다. 개별 요청의 원문, 실제 인증정보와 대상 식별자는 제외했습니다.

## 코드 찾아보기

| 경로 | 확인할 내용 |
| --- | --- |
| [보고서 서비스](apps/internal-report-service/) | 정상 동작을 비교할 때 사용한 Flask 앱, PDF 변환, ZIP 다운로드 |
| [Kubernetes 매니페스트](gitops/apps/internal-report-service/deployment.yaml) | 비루트 실행, 상태 확인, 단일 파드와 `Recreate` 전략 |
| [Kubernetes Audit](cluster-bootstrap/kubeadm/audit/) | API 감사 정책과 공개본의 기록 범위 |
| [Falco](gitops/platform/falco/) | `modern_ebpf` 설정, 사용자 정의 규칙 8개, 노드별 로그 조회 |
| [Argo CD](gitops/bootstrap/) | 보고서 앱과 Falco의 Application 설정 |
| [Amazon EKS](infrastructure/terraform/eks/) | Terraform으로 관리하는 VPC, 노드 그룹, IAM 역할과 로그 보관 |
| [Helm 실습](gitops/apps/hello-kubeadm/) | 별도 예제 앱의 배포, 복제본 변경, 롤백 |

## 로컬 실행과 검증

Docker로 보고서 앱을 실행한 뒤 [로컬 화면](http://127.0.0.1:5000/)에서 예제 문서를 열 수 있습니다.

```sh
docker build -t internal-report-service:local apps/internal-report-service
docker run --rm -p 127.0.0.1:5000:5000 internal-report-service:local
```

<details>
<summary>보고서 앱 화면 보기</summary>

![보고서 목록과 문서 변환 화면](docs/report-service.png)

</details>

[검증 안내](docs/verification.md)에 필요한 도구와 설치 방법이 있습니다. [GitHub Actions 실행 로그](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/actions/workflows/verify.yml)에서는 공개 코드의 최신 검사 결과를 볼 수 있습니다.

| 명령 | 실행 내용 |
| --- | --- |
| `make test` | 앱 기능, 차트와 배포 설정 검사 |
| `make falco` | Falco 의존 차트 다운로드와 매니페스트 렌더링 |
| `make terraform` | AWS 자원을 생성하지 않고 구성과 역할 이름 검사 |
| `make rollout` | 임시 kind 클러스터에서 앱 응답 확인과 Helm 롤백 |

<details>
<summary>배포 방식과 장애 해결 기록</summary>

**보고서 서비스의 업데이트 방식**
생성 파일과 세션 키를 파드마다 따로 보관합니다. 업데이트 중 두 버전이 요청을 나눠 받으면 방금 만든 파일을 다음 요청에서 찾지 못할 수 있습니다. [Deployment](gitops/apps/internal-report-service/deployment.yaml)는 기존 파드를 종료한 뒤 새 파드를 띄웁니다. 교체 중에는 요청이 잠시 중단되며 기존 파일도 사라집니다.

**Helm 롤백과 리비전**
별도 예제 앱인 `hello-kubeadm`에서 복제본을 2개에서 3개로 늘린 뒤 첫 설정으로 되돌렸습니다. 파드는 다시 2개가 되고 이력에는 리비전 3이 남았습니다. [당시 실습 기록](docs/experiments/helm-hello-kubeadm.md)과 [kind 재현 스크립트](scripts/rollout.sh)를 함께 볼 수 있습니다.

**Falco 드라이버 초기화 오류**
노드의 커널과 호환되는 드라이버가 없어 로딩이 중단됐습니다. 드라이버를 바꾼 뒤에도 초기화가 실패해 호스트와 컨테이너에서 보이는 BTF 경로를 비교했습니다. 차트 버전과 확인 결과는 [배포 문제 해결 기록](docs/reports/falco-gitops-troubleshooting-report.md)에 남겼습니다.

</details>

## 기여와 공개 범위

저장소 관리자는 보고서 서비스 초기 구현과 저장소 구조 정리를 맡았습니다. 세 시나리오의 결과와 인프라 구성은 팀 작업입니다. 공개 과정에서 한글 PDF 지원과 자동 검증을 추가했습니다.

[원본과 변경 내역](docs/engineering-notes.md)에 공개 코드와 당시 실습 환경의 차이를 정리했습니다. 공격 실행 코드, 상세 재현 절차, 원본 로그와 팀의 비공개 이력은 제외했습니다.
