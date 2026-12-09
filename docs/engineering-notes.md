# 팀 프로젝트 코드와 공개 후 변경 사항

팀 저장소에서 공개할 파일을 골라 기존 디렉터리 구조에 맞춰 옮겼습니다. 팀원별 커밋, 미병합 브랜치, 운영 로그와 실습 계정 정보는 가져오지 않았습니다. 이 저장소의 커밋 작성자는 공개본을 정리한 사람입니다.

[레드팀 실습 결과](red-team.md)는 팀이 당시 확인한 영향과 정책 적용 전후의 관측값을 요약한 기록입니다. 공개용으로 추가한 테스트는 아래에 따로 정리했습니다.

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

[v0.1.0](https://github.com/L3V3L-Z3R0/kubernetes-security-engineering/releases/tag/v0.1.0)은 공개 저장소를 처음 만들 때 별도로 작성한 예제입니다. 팀 프로젝트 코드는 v0.2.0부터 수록했습니다. 공격 실습용 구현과 재현 절차는 공개 범위에서 제외했습니다.
