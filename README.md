# Kubernetes Red Team Lab

**2026년 8월 3일 ~ 10월 17일 | 8인 팀 | PM 및 시나리오 개발**

kubeadm 클러스터 한 곳과 Amazon EKS 클러스터 두 곳에서 각 서비스가 읽거나 변경할 수 있는 자원을 조사했습니다. 팀이 확인한 문제는 총 11건입니다. 보고서 서비스에서는 Kyverno 정책을 적용해 허용 범위 밖의 변경 요청 두 건을 차단하고 정상 조회가 유지되는지 확인했습니다.

저는 PM으로 일정을 조율하고 팀원들의 결과를 모아 최종 발표를 진행했습니다. 내부 보고서와 Webhook 시나리오를 팀원들과 함께 설계하고 개발했으며, 외부 훈련 환경의 검증도 맡았습니다.

[담당 업무와 설계 결정](docs/engineering-notes.md) / [팀 실습 결과](docs/red-team.md) / [집계표 CSV](docs/evidence/) / [공개 코드 테스트](docs/verification.md)

## 담당 업무

| 작업 | 담당 내용과 관련 코드 |
| --- | --- |
| 보고서 앱 | 비교용 [Flask 앱](apps/internal-report-service/app.py)과 실습용 버전을 개발했습니다. PDF 변환과 ZIP 압축을 구현하고 [이미지 빌드](.github/workflows/internal-report-service-image.yaml)와 [Kubernetes 배포](docs/engineering-notes.md#단일-파드와-recreate)를 구성했습니다. |
| Webhook | 앱 개발과 AWS 배포에 참여했습니다. 환경별 Helm 설정에서 [ECR 이미지를 다이제스트로 고정](docs/engineering-notes.md#webhook-배포-버전-관리)하고 [검증 결과](docs/red-team.md#3-webhook-연동-서비스)를 팀 기술 문서에 남겼습니다. |
| Helm | 팀 저장소를 만들고 기존 YAML을 [Helm 차트](gitops/apps/hello-kubeadm/)로 옮겼습니다. [확장과 롤백 실습](docs/experiments/helm-hello-kubeadm.md)에서 리비전별 파드 수와 서비스 응답을 확인했습니다. |
| 외부 훈련 | 내부 서비스와 지정된 Kubernetes 및 AWS 자원의 접근 범위를 검증했습니다. 팀은 결과를 [20개 평가 항목](docs/red-team.md#별도-훈련-환경)으로 정리했습니다. |

## 실습 환경 구성

![보고서 서비스는 EC2 세 대의 kubeadm 환경에서 운영했다. ModelGate와 Webhook은 각각 독립된 EKS 클러스터를 사용했다.](docs/lab-architecture.svg)

## 팀 검증 결과

| 시나리오 | 확인한 영향 |
| --- | --- |
| [01 내부 보고서](docs/red-team.md#1-내부-보고서-서비스) | 보고서 처리에 필요하지 않은 Kubernetes Secret을 조회할 수 있었습니다. |
| [02 ModelGate](docs/red-team.md#2-modelgate-모델-검증-서비스) | 전용 노드에서 사전에 정한 작업이 root로 실행됐고, 지정한 EC2 인스턴스의 태그가 바뀌었습니다. |
| [03 Webhook](docs/red-team.md#3-webhook-연동-서비스) | 지정 Secret을 조회하고 비공개 EC2에 제한 사용자로 접속했습니다. 업무 범위 밖의 S3 객체도 읽을 수 있었습니다. |

![내부 보고서 High 2건, ModelGate High 4건, Webhook High 4건과 Medium 1건. 외부 훈련 20개 항목은 별도 집계했다.](docs/scenario-results.svg)

ModelGate와 Webhook은 개선안을 제안한 단계이며, 조치 후 재시험은 남아 있습니다.

### 보고서 서비스의 정책 적용 전후

팀은 [Falco 이벤트 집계](docs/evidence/falco-events.csv)와 [감사 기록 분석](docs/red-team.md#런타임에서-관측한-이벤트)을 바탕으로 워크로드 변경과 Secret 조회에 서로 다른 서비스 계정이 쓰인 것을 확인했습니다. Kyverno로 워크로드가 사용할 수 있는 계정을 제한한 뒤 아래 세 요청을 다시 보냈습니다.

| 요청 | 적용 전 | 적용 후 |
| --- | --- | --- |
| 허용 범위 밖의 Pod 생성 | 허용 | 거부, HTTP 400 |
| 허용 범위 밖의 Deployment 변경 | 허용 | 거부, HTTP 400 |
| 정상 Deployment 조회 | 허용 | 허용, HTTP 200 |

[정책 검증 기록](docs/red-team.md#kyverno-적용-전후) / [응답 집계표](docs/evidence/kyverno-results.csv)

## 공개 코드 실행

[![공개 코드 테스트](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/actions/workflows/verify.yml)

저장소를 공개하면서 한글 PDF 변환과 자동 테스트를 추가했습니다. CI는 보고서 앱, 배포 설정, Helm 롤백을 검사합니다. 당시 레드팀 실습과 Kyverno 정책 시험은 CI 범위에서 제외했습니다.

### 보고서 앱

```sh
docker build -t internal-report-service:local apps/internal-report-service
docker run --rm -p 127.0.0.1:5000:5000 internal-report-service:local
```

[로컬 화면](http://127.0.0.1:5000/)에서 예제 문서를 PDF나 ZIP으로 내려받을 수 있습니다. 위 명령으로 실행한 컨테이너를 종료하면 생성 파일도 삭제됩니다. [앱 실행 안내](apps/internal-report-service/)와 [파일 변환 테스트](tests/test_report_service.py)에서 세부 동작을 확인할 수 있습니다.

<details>
<summary>앱 화면 보기</summary>

![보고서 목록과 문서 변환 화면](docs/report-service.png)

</details>

### Helm 롤백

`make rollout`은 임시 kind 클러스터에 보고서 앱을 배포한 뒤, 별도 예제 앱인 `hello-kubeadm`으로 롤백을 시험합니다. [검증 스크립트](scripts/rollout.sh)는 리비전별 파드 수와 Service에 등록된 파드를 대조하고, 처음 설치한 매니페스트와 롤백 후 매니페스트를 비교합니다.

[실행 환경과 테스트 방법](docs/verification.md) / [GitHub Actions 실행 기록](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/actions/workflows/verify.yml)

### 인프라와 관측 설정

- [EKS Terraform](infrastructure/terraform/eks/)에서 VPC, 노드 그룹, IAM 역할과 로그 보관 설정을 관리합니다.
- [Argo CD](gitops/bootstrap/)는 보고서 앱과 [Falco 차트](gitops/platform/falco/)를 각각 동기화합니다.
- [kubeadm 감사 정책](cluster-bootstrap/kubeadm/audit/)과 [Falco 배포 문제 해결 기록](docs/reports/falco-gitops-troubleshooting-report.md)에 관측 환경을 구성한 과정을 남겼습니다.

팀 저장소와 원본 로그는 비공개입니다. [공개 범위와 변경 내역](docs/engineering-notes.md#공개-범위)에 프로젝트 당시 코드와 이후 수정 사항을 정리했습니다.
