# Kubernetes Security Engineering

[![Verify](https://github.com/L3V3L-Z3R0/kubernetes-security-engineering/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/L3V3L-Z3R0/kubernetes-security-engineering/actions/workflows/verify.yml)

팀 프로젝트에서 만든 Flask 보고서 서비스와 Kubernetes 운영 코드입니다. kubeadm 클러스터에서 앱 배포, Helm 롤백, API 감사 로그와 Falco 이벤트 수집을 실습했습니다. AWS 환경은 별도의 Terraform 구성으로 관리했습니다.

[앱 실행](#로컬에서-실행하기) / [배포 구성](gitops/) / [테스트](docs/verification.md) / [원본과 변경 내역](docs/engineering-notes.md)

## 코드 둘러보기

| 구성 | 구현 내용 |
| --- | --- |
| [보고서 서비스](apps/internal-report-service/) | 텍스트 문서 조회, PDF 변환, ZIP 압축, 최근 생성 파일 목록 |
| [Kubernetes 배포](gitops/apps/internal-report-service/deployment.yaml) | 단일 파드, `Recreate` 업데이트, 상태 확인, 비루트 컨테이너 |
| [Helm 차트](gitops/apps/hello-kubeadm/) | 환경별 Service 설정, 복제본 수 변경과 롤백 |
| [Argo CD](gitops/bootstrap/) | 앱 매니페스트와 Falco 차트를 각각 동기화 |
| [Kubernetes Audit](cluster-bootstrap/kubeadm/audit/) | API 서버에서 기록할 요청과 감사 수준 지정 |
| [Falco](gitops/platform/falco/) | `modern_ebpf` 드라이버, 사용자 정의 규칙 8개, 노드별 로그 조회 |
| [Amazon EKS](infrastructure/terraform/eks/) | VPC, 관리형 노드 그룹, IAM 역할, VPC CNI Pod Identity, CloudWatch 로그 보존 |

## 로컬에서 실행하기

```sh
docker build -t internal-report-service:local apps/internal-report-service
docker run --rm -p 127.0.0.1:5000:5000 internal-report-service:local
```

[보고서 목록](http://127.0.0.1:5000/)에서 예제 문서를 열거나 PDF와 ZIP으로 내려받을 수 있습니다. 컨테이너를 종료하면 생성한 파일도 사라집니다.

![보고서 목록과 문서별 보기, PDF 변환, ZIP 압축 버튼](docs/report-service.png)

## 배포하면서 확인한 점

**보고서 서비스의 업데이트 방식**
생성 파일과 세션 키를 파드마다 따로 보관합니다. 업데이트 중 두 버전이 요청을 나눠 받으면 방금 만든 파일을 다음 요청에서 찾지 못할 수 있습니다. [Deployment](gitops/apps/internal-report-service/deployment.yaml)는 기존 파드를 종료한 뒤 새 파드를 띄웁니다. 교체 중에는 요청이 잠시 중단되며 기존 파일도 사라집니다.

**Helm 롤백과 리비전**
별도 예제 앱인 `hello-kubeadm`에서 복제본을 2개에서 3개로 늘린 뒤 첫 설정으로 되돌렸습니다. 파드는 다시 2개가 되고 이력에는 리비전 3이 남았습니다. [당시 실습 기록](docs/experiments/helm-hello-kubeadm.md)과 [kind 재현 스크립트](scripts/rollout.sh)를 함께 볼 수 있습니다.

**Falco 드라이버 초기화 오류**
노드의 커널과 호환되는 드라이버가 없어 로딩이 중단됐습니다. 드라이버를 바꾼 뒤에도 초기화가 실패해 호스트와 컨테이너에서 보이는 BTF 경로를 비교했습니다. 차트 버전과 확인 결과는 [배포 문제 해결 기록](docs/reports/falco-gitops-troubleshooting-report.md)에 남겼습니다.

## 프로젝트 범위

저장소 관리자는 보고서 서비스 초기 구현과 저장소 구조 정리를 맡았습니다. 인프라, 배포 설정, 실습 기록은 팀 작업을 함께 담았습니다. 공개 과정에서 환경 식별자를 교체하고 한글 PDF 지원과 자동 검증을 추가했습니다. [변경 내역](docs/engineering-notes.md)에서 작업별 차이를 확인할 수 있습니다.
