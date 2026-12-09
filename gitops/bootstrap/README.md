# Argo CD Applications

두 Application은 Argo CD의 `default` 프로젝트를 사용합니다. 이 저장소의 `main` 브랜치에서 변경 사항을 읽고, 수동으로 동기화할 때 Argo CD가 설치된 클러스터에 적용합니다.

포크한 저장소를 연결하려면 두 파일의 `spec.source.repoURL`을 바꾸세요. 기본 브랜치가 다르면 `targetRevision`도 함께 수정합니다.

- [보고서 서비스](internal-report-service-application.yaml)는 Kubernetes 매니페스트를 `report-service-lab`에 배포합니다. [노드 라벨과 이미지](../README.md)를 먼저 준비하세요.
- [Falco](argocd/)는 Helm 차트와 팀 설정 파일을 함께 읽습니다. Argo CD에서 공식 차트를 내려받을 수 있어야 합니다.

kubeadm의 [감사 정책](../../cluster-bootstrap/kubeadm/audit/)은 컨트롤 플레인 노드에서 별도로 관리합니다. API 서버가 시작할 때 이 파일을 읽습니다.
