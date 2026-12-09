# Kubernetes 배포

| 대상 | 배포 단위 | 네임스페이스 |
| --- | --- | --- |
| [보고서 서비스](apps/internal-report-service/) | Kubernetes 매니페스트 | `report-service-lab` |
| [hello-kubeadm](apps/hello-kubeadm/) | Helm 차트 | `helm-study` |
| [Falco](platform/falco/) | 공식 차트를 의존성으로 갖는 Helm 차트 | `falco` |

[Argo CD Application](bootstrap/)은 보고서 서비스와 Falco를 각각 관리합니다. `hello-kubeadm`은 Helm으로 직접 설치하고 리비전을 확인하는 예제입니다.

## 보고서 서비스

[Deployment](apps/internal-report-service/deployment.yaml)는 `node-role.kubernetes.io/app` 라벨의 값이 빈 문자열인 노드에서 실행됩니다. 컨테이너는 5000번 포트를 열고 [Service](apps/internal-report-service/service.yaml)는 클러스터 내부의 80번 포트로 연결합니다. 준비 상태와 생존 여부는 `GET /health`로 확인합니다.

기본 이미지는 `internal-report-service:local`입니다. 저장소 루트에서 `make rollout`을 실행하면 임시 kind 노드에 라벨을 붙이고 이미지를 적재한 뒤 배포합니다. 다른 클러스터에서는 대상 노드에 이미지를 먼저 적재하거나 노드가 접근할 수 있는 레지스트리 주소로 바꿔야 합니다.

[이미지 게시 워크플로](../.github/workflows/internal-report-service-image.yaml)를 수동 실행하면 해당 저장소의 GHCR 패키지에 `sha-<커밋>` 태그로 올립니다. 매니페스트의 이미지 값은 자동으로 바뀌지 않습니다.

## 환경별 설정

[팀 설정 디렉터리](environments/team-lab/)에는 Helm 실습의 NodePort 설정과 Falco 설정이 있습니다. 공개본에서 외부 알림은 꺼져 있습니다. 감사 정책과 Falco 규칙의 예시 계정 및 네임스페이스는 배포 환경에 맞춰 지정하세요.
