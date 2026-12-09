# 담당 업무와 공개 코드 범위

## 프로젝트에서 맡은 일

### 프로젝트 관리와 발표

8인 팀의 PM으로 일정을 관리하고 각자 작성한 실습 결과와 기술 자료를 취합했습니다. 최종 발표에서는 세 실습 환경에서 확인한 영향, 정책 적용 전후의 차이, 외부 훈련 결과를 설명했습니다.

### 시나리오 설계와 개발

**[01 내부 보고서 서비스](red-team.md#1-내부-보고서-서비스)**

팀원들과 시나리오를 설계하고 정상 동작을 비교할 [Flask 앱](../apps/internal-report-service/)과 실습용 버전을 개발했습니다. 보고서 조회, PDF 변환, ZIP 다운로드를 구현하고 [이미지 빌드](../.github/workflows/internal-report-service-image.yaml)와 [Kubernetes 배포](../gitops/apps/internal-report-service/)를 구성했습니다. 공개본에는 비교용 앱을 담았습니다.

**[03 Webhook 연동 서비스](red-team.md#3-webhook-연동-서비스)**

팀원들과 시나리오를 설계하고 서비스 개발과 AWS 실습 환경 배포를 진행했습니다. GitOps로 관리하는 Helm 설정을 환경별로 나누고, ECR 이미지의 다이제스트를 배포 설정에 반영해 배포 버전을 고정했습니다. HTTPS 접속 설정과 컨테이너 실행 사용자 설정도 정리했습니다. 환경 구성과 검증 결과는 팀 지식 베이스에 기록했습니다.

이 환경의 전용 앱과 배포 파일은 비공개입니다. 저장소에 있는 [EKS Terraform 구성](../infrastructure/terraform/eks/)은 팀이 사용한 공통 인프라 코드입니다.

### 외부 훈련 환경 검증

외부 훈련 환경의 검증을 맡았습니다. 확인한 범위는 훈련용 내부 서비스와 지정된 Kubernetes 및 AWS 자원입니다. [평가 항목 20개](red-team.md#별도-훈련-환경)는 팀이 정리한 전체 결과이며, 자체 구축 환경의 발견사항 11건과 구분했습니다.

### 공용 저장소와 Helm

팀 공용 저장소를 만들고 앱 소스, 배포 설정, 인프라 코드의 디렉터리를 구분했습니다. 기존 Kubernetes 예제 앱을 [Helm 차트](../gitops/apps/hello-kubeadm/)로 옮겨 공통 템플릿과 환경별 설정을 분리했습니다. 복제본 수를 2개에서 3개로 늘렸다가 첫 설정으로 되돌리고, 리비전과 준비된 파드 수를 [실습 기록](experiments/helm-hello-kubeadm.md)에 남겼습니다.

## 팀 작업과 공개본

ModelGate 시나리오, 공통 EKS 인프라, Falco와 감사 정책, Kyverno 적용 결과는 팀 산출물로 소개합니다. 각 시나리오의 영향과 심각도 역시 팀이 정리한 결과입니다.

팀 저장소에서 공개할 파일을 골라 디렉터리 구조를 유지했습니다. 원본의 개인별 커밋과 미병합 브랜치는 비공개 저장소에 남아 있습니다. 이 저장소의 커밋 이력은 공개본을 정리한 시점부터 시작합니다.

## 원본에서 가져온 부분

| 경로 | 팀 프로젝트에서 사용한 내용 | 공개하면서 바꾼 부분 |
| --- | --- | --- |
| [보고서 서비스](../apps/internal-report-service/) | Flask 라우트, 화면, 스타일, 예제 문서, 생성 파일 관리 | 한글 PDF용 글꼴 처리, 컨테이너 패키지, 실행 안내 |
| [배포 매니페스트](../gitops/apps/internal-report-service/) | Namespace, Service, Deployment | 사설 이미지 경로를 로컬 이미지로 교체 |
| [이미지 빌드](../.github/workflows/internal-report-service-image.yaml) | Buildx로 Linux AMD64 이미지를 빌드해 GHCR에 게시 | 수동 실행으로 전환하고 저장소별 패키지 경로와 커밋 태그 사용 |
| [hello-kubeadm](../gitops/apps/hello-kubeadm/) | 차트, [팀 설정](../gitops/environments/team-lab/hello-kubeadm-values.yaml), [실습 기록](experiments/helm-hello-kubeadm.md) | 그대로 유지 |
| [Argo CD](../gitops/bootstrap/) | 각 Application의 대상 경로와 네임스페이스 | 공개 저장소를 참조하고 수동 동기화 사용 |
| [감사 정책](../cluster-bootstrap/kubeadm/audit/) | 요청 종류와 계정에 따른 기록 범위 | 계정 예시 사용, 요청 본문 제외 |
| [Falco](../gitops/platform/falco/) | 차트 구성, 탐지 규칙, 로그 조회 스크립트, 장애 기록 | 실습망에 종속된 조건과 임시 디버깅 설정 정리, 외부 전송 끄기, 차트 의존성 고정 |
| [EKS](../infrastructure/terraform/eks/) | 서브넷 구성, 노드 그룹, 역할별 IAM 정책, 로그 설정 | API 접근 범위, 역할 이름, 리전 처리, 공급자 체크섬 정리 |

## 공개하면서 추가한 검증

- [앱 테스트](../tests/test_report_service.py)는 생성한 PDF에서 문자열을 다시 읽고 ZIP 안의 문서를 원본과 비교합니다. 기존 영문 문서는 Helvetica를 유지합니다. 한글이 있는 문서는 지정한 글꼴로 변환합니다.
- [배포 테스트](verification.md)는 임시 클러스터에 보고서 앱을 올리고 별도 Helm 차트로 팀의 롤백 실습을 반복합니다.
- [Terraform 테스트](../infrastructure/terraform/eks/tests/config.tftest.hcl)는 같은 AWS 계정에 여러 실습 환경을 만들 때 역할 이름에 클러스터 이름이 들어가는지, 길이 제한을 지키는지 확인합니다.

## 버전

[v0.1.0](https://github.com/L3V3L-Z3R0/kubernetes-red-team-lab/releases/tag/v0.1.0)은 공개 저장소를 처음 만들 때 별도로 작성한 예제입니다. 팀 프로젝트 코드는 v0.2.0부터 수록했습니다. 공격 실습용 구현과 재현 절차는 공개 범위에서 제외했습니다.
