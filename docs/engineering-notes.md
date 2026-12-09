# 담당 업무와 설계 결정

2026년 8월부터 10월까지 8명이 참여한 프로젝트입니다. 저는 PM으로 일정을 조율하고, 각자 맡은 환경의 구성과 검증 결과를 모아 최종 발표를 진행했습니다. 개발은 내부 보고서 서비스와 Webhook 연동 서비스에 참여했습니다.

## 내부 보고서 서비스

팀원들과 첫 번째 시나리오를 설계하고 정상 동작을 비교할 Flask 앱과 실습용 버전을 개발했습니다. 공개한 [앱 코드](../apps/internal-report-service/app.py)에는 문서 조회, PDF 변환, ZIP 압축, 최근 생성 파일 목록이 들어 있습니다. 컨테이너 [이미지 빌드](../.github/workflows/internal-report-service-image.yaml)와 [Kubernetes 배포](../gitops/apps/internal-report-service/)도 맡았습니다.

### 단일 파드와 Recreate

보고서 변환과 다운로드는 서로 다른 HTTP 요청입니다. 변환 파일은 파드 안에 저장되고 세션 키도 파드마다 다릅니다. 업데이트 중 두 버전이 동시에 요청을 받으면 변환을 처리한 파드와 다운로드를 처리할 파드가 달라질 수 있습니다.

[Deployment](../gitops/apps/internal-report-service/deployment.yaml)는 복제본을 하나만 두고 `Recreate`로 교체합니다. 이 방식에서는 새 파드가 준비될 때까지 서비스가 중단되고, 기존 파드에 저장한 파일도 사라집니다. 여러 파드에서 같은 파일을 계속 제공하려면 파일 저장소와 세션 키 관리 방식을 함께 바꿔야 합니다.

## Webhook 배포 버전 관리

세 번째 시나리오도 팀원들과 함께 설계했습니다. 앱 개발과 AWS 배포에 참여했고, 환경별 Helm 설정과 컨테이너 이미지 버전을 관리했습니다.

같은 이미지 태그를 다시 쓰면 Git에 남은 설정만으로는 당시 어떤 빌드가 배포됐는지 구분하기 어렵습니다. 그래서 ECR 이미지의 다이제스트를 배포 설정에 기록했습니다. 설정을 변경한 커밋에서 해당 버전의 이미지를 식별할 수 있습니다.

HTTPS 접속 설정과 컨테이너 실행 사용자도 조정했습니다. 구성과 검증 결과는 팀 기술 문서에 정리했습니다. Webhook 전용 소스와 배포 파일은 비공개이며, [확인한 영향과 검증 범위](red-team.md#3-webhook-연동-서비스)를 공개했습니다.

## 공용 저장소와 Helm 실습

팀 저장소를 만들 때 앱 소스, 배포 설정, 인프라 코드를 나눴습니다. 예제 앱 `hello-kubeadm`은 한 파일에 있던 리소스를 [Helm 템플릿](../gitops/apps/hello-kubeadm/templates/)으로 옮겼습니다. 로컬 설정은 ClusterIP를 쓰고 [팀 환경](../gitops/environments/team-lab/hello-kubeadm-values.yaml)에서는 Service 유형과 포트를 덮어씁니다.

처음에는 워커 노드에서 포트 포워딩을 시도하다가 API 서버에 연결하지 못했습니다. 해당 노드에 kubeconfig가 없어 설정이 갖춰진 컨트롤 플레인에서 다시 실행했습니다. 롤백 후에는 HTTP 응답과 EndpointSlice에 등록된 파드 두 개를 확인했습니다.

- [당시 실습 기록](experiments/helm-hello-kubeadm.md)에 설치, 확장, 롤백 순서와 리비전이 남아 있습니다.
- [공개 후 추가한 검사](../scripts/rollout.sh)는 임시 kind 클러스터에서 이 과정을 반복하고 처음과 마지막 리비전의 매니페스트를 비교합니다.

## 외부 훈련과 팀 성과

외부 훈련 환경에서 내부 서비스와 지정된 Kubernetes 및 AWS 자원에 대한 접근 범위를 검증했습니다. 팀이 정리한 [외부 평가 항목 20개](red-team.md#별도-훈련-환경)는 자체 실습에서 기록한 11건과 별도로 집계했습니다.

ModelGate 시나리오, 공통 EKS 인프라, Falco와 감사 정책, Kyverno 적용 결과는 팀 작업입니다. [시나리오별 결과](red-team.md)의 심각도도 팀이 분류했습니다.

## 공개 범위

팀 저장소의 디렉터리 구조를 유지해 공개할 파일을 옮겼습니다. 원본 커밋과 미병합 브랜치, 실습용 공격 코드와 상세 재현 절차는 비공개로 유지합니다. 이 저장소의 커밋 이력은 공개본을 만든 시점부터 시작합니다.

| 코드 | 팀 프로젝트에서 사용한 부분 | 공개하면서 변경한 부분 |
| --- | --- | --- |
| [보고서 서비스](../apps/internal-report-service/) | Flask 라우트, 화면, 예제 문서, 파일 변환 | 한글 글꼴, 문서 인코딩과 PDF 본문 처리 |
| [앱 배포](../gitops/apps/internal-report-service/) | Namespace, Service, Deployment | 사설 이미지 주소를 로컬 이미지로 교체 |
| [이미지 빌드](../.github/workflows/internal-report-service-image.yaml) | Buildx로 Linux AMD64 이미지를 빌드해 GHCR에 게시 | 수동 실행, 저장소별 패키지 경로와 커밋 태그 사용 |
| [hello-kubeadm](../gitops/apps/hello-kubeadm/) | 차트 템플릿, 기본값, 팀 환경 설정 | 실행 안내와 실습 기록의 표현 정리 |
| [Argo CD](../gitops/bootstrap/) | Application의 대상 경로와 네임스페이스 | 공개 저장소를 참조하고 수동 동기화 사용 |
| [감사 정책](../cluster-bootstrap/kubeadm/audit/) | 요청과 계정별 기록 범위 | 계정 이름 교체, 요청 본문 제외 |
| [Falco](../gitops/platform/falco/) | 차트, 규칙, 로그 조회 스크립트 | 실습망 전용 조건과 임시 디버깅 설정 제거, 외부 전송 중단, 차트 의존성 고정 |
| [EKS](../infrastructure/terraform/eks/) | 네트워크, 노드 그룹, IAM 역할, 로그 설정 | 프라이빗 API 엔드포인트, 클러스터별 역할 이름, 리전 설정과 공급자 체크섬 조정 |

[자동 검증](verification.md)은 공개 과정에서 추가했습니다. [v0.1.0](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/releases/tag/v0.1.0)은 별도로 작성한 초기 예제입니다. 팀 프로젝트 코드는 v0.2.0부터 포함했습니다.
