# Falco Application

[falco-application.yaml](falco-application.yaml)은 팀에서 사용한 Argo CD Application을 공개 저장소 경로에 맞춰 수정한 파일입니다. `main`의 [Falco 차트](../../platform/falco/README.md)와 [환경별 설정](../../environments/team-lab/falco-values.yaml)을 읽습니다.

Argo CD에서 수동으로 동기화하면 같은 클러스터의 `falco` 네임스페이스에 배포합니다. 네임스페이스가 없으면 `CreateNamespace=true` 옵션에 따라 새로 만듭니다.

Falco는 노드 수준의 권한과 클러스터 범위 리소스를 사용합니다. 적용 전에 `default` AppProject가 이 리소스들을 허용하는지 확인하세요.

Application에는 `resources-finalizer.argocd.argoproj.io`가 설정돼 있습니다. Application을 삭제하면 관리 중인 리소스도 함께 삭제될 수 있습니다.

공개 저장소에서는 [Helm 렌더링](../../platform/falco/README.md)까지 확인했습니다. Argo CD 동기화와 노드에서의 실행 결과는 대상 클러스터에서 확인해야 합니다.
