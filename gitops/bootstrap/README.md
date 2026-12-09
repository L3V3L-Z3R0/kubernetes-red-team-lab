# Argo CD Applications

두 Application 모두 이 저장소의 `main`을 읽고 수동으로 동기화합니다. Argo CD의 대상 클러스터와 변경 목록을 먼저 확인하세요.

- [보고서 서비스](internal-report-service-application.yaml)는 일반 YAML을 읽습니다. [노드 라벨과 이미지](../README.md)를 먼저 준비하세요.
- [Falco](argocd/)는 Helm 차트와 팀 설정 파일을 함께 읽습니다. 공식 차트를 받을 수 있어야 하며 노드 수준의 권한을 사용합니다.

kubeadm의 [감사 정책](../../cluster-bootstrap/kubeadm/audit/)은 API 서버가 시작할 때 읽습니다. 이 Application들이 관리하는 리소스에는 포함되지 않습니다.
