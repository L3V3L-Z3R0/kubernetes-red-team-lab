# Kubernetes 배포

| 대상 | 배포 단위 | 네임스페이스 |
| --- | --- | --- |
| [보고서 서비스](apps/internal-report-service/) | Kubernetes 매니페스트 | `report-service-lab` |
| [hello-kubeadm](apps/hello-kubeadm/) | Helm 차트 | `helm-study` |
| [Falco](platform/falco/) | 공식 Helm 차트와 팀 설정 | `falco` |

[Argo CD Application](bootstrap/)은 보고서 서비스와 Falco를 각각 관리합니다. `hello-kubeadm`은 Helm으로 직접 설치하고 리비전을 확인하는 예제입니다.

## 보고서 서비스

[Deployment](apps/internal-report-service/deployment.yaml)는 `node-role.kubernetes.io/app` 라벨의 값이 빈 문자열인 노드에서 실행됩니다. [Service](apps/internal-report-service/service.yaml)는 클러스터 내부에서 80번 포트로 받은 요청을 컨테이너의 5000번 포트로 전달합니다. 준비 상태와 생존 여부는 모두 `GET /health`로 확인합니다.

보고서 파일과 세션 키는 파드마다 다릅니다. 업데이트 중에 두 파드가 동시에 요청을 받지 않도록 복제본은 하나로 두고 `Recreate`를 사용합니다. 파드를 교체하는 동안에는 서비스가 잠시 중단됩니다.

기본 이미지는 `internal-report-service:local`입니다. 저장소 루트에서 `make rollout`을 실행하면 임시 kind 노드에 라벨을 붙이고 이미지를 불러온 뒤 배포합니다. 다른 클러스터에서도 로컬 이미지를 쓰려면 대상 노드에 이미지를 미리 넣어 두세요.

[이미지 게시 워크플로](../.github/workflows/internal-report-service-image.yaml)를 수동 실행하면 `linux/amd64` 이미지를 빌드해 GitHub Container Registry에 `sha-<커밋>` 태그로 올립니다. 게시한 이미지를 쓰려면 Deployment에서 이미지 경로와 태그를 직접 바꿔야 합니다.

## 환경별 설정

[팀 설정](environments/team-lab/)에는 hello-kubeadm의 NodePort 설정과 Falco 설정이 있습니다. Falco의 외부 알림은 꺼져 있습니다. [감사 정책](../cluster-bootstrap/kubeadm/audit/)과 Falco 규칙에는 예시 계정과 네임스페이스가 들어 있으므로 환경에 맞게 바꿔야 합니다.
