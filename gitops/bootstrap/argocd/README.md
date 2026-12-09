# Falco Application

[falco-application.yaml](falco-application.yaml)은 팀에서 사용한 Argo CD Application을 공개 저장소 경로에 맞춰 수정한 파일입니다. `main`의 [Falco 차트](../../platform/falco/README.md)와 [환경별 설정](../../environments/team-lab/falco-values.yaml)을 읽습니다.

동기화는 수동입니다. 대상은 Argo CD가 설치된 클러스터의 `falco` 네임스페이스입니다. 동기화할 때 네임스페이스가 없으면 새로 만듭니다.

적용 전에는 대상 클러스터와 AppProject 권한을 확인하세요. Falco는 노드 수준의 권한과 클러스터 범위 리소스를 사용합니다. 원본의 삭제 finalizer도 남아 있으므로 Application을 삭제하면 관리 중인 리소스가 함께 삭제될 수 있습니다.

이 예제에는 저장소 인증정보가 없습니다. 공개본은 Helm 렌더링까지 확인했습니다.
