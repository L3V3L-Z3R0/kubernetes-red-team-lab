# Report API Helm 차트

[보고서 조회 API](../../service/README.md)를 배포하는 차트입니다. 릴리스마다 Deployment, ClusterIP Service, ServiceAccount를 하나씩 만듭니다. 세 리소스 모두 릴리스 이름을 쓰므로 영문 소문자로 시작하는 이름을 지정하세요.

## 로컬에서 확인하기

저장소 루트에서 실행합니다. Helm으로 차트를 렌더링하고 pytest로 생성된 리소스를 확인합니다. 이 단계에는 클러스터가 필요 없습니다.

```sh
helm lint --strict charts/report-api
helm template catalog charts/report-api --namespace demo
python -m pip install -r tests/requirements.txt
python -m pytest -q tests/test_chart.py
```

[테스트](../../tests/test_chart.py)는 Service가 같은 릴리스의 파드만 선택하는지, 프로브가 앱 포트에 연결되는지, 설정을 덮어써도 Deployment의 셀렉터가 유지되는지 확인합니다.

## 실행 환경

기본값으로 파드 두 개를 띄웁니다. Service의 80번 포트가 컨테이너의 8080번 포트로 연결됩니다. 준비 상태는 `/readyz`, 프로세스 상태는 `/healthz`로 확인합니다.

앱은 Kubernetes API를 호출하지 않으므로 별도 RBAC 권한을 부여하지 않고 토큰 자동 마운트도 껐습니다. 컨테이너는 UID와 GID 10001로 실행합니다. 루트 파일 시스템은 읽기 전용이고 Gunicorn의 임시 파일을 위해 `/tmp`에 32Mi 크기의 `emptyDir`을 마운트합니다. 이 볼륨은 파드가 삭제되면 함께 사라집니다.

| 설정 | 기본값 |
| --- | --- |
| `replicaCount` | 2 |
| `service.port` | 80 |
| `image.repository` / `image.tag` | `report-api` / `0.1.0` |
| `image.pullPolicy` | `IfNotPresent` |
| `resources.requests` | CPU 50m, 메모리 64Mi |
| `resources.limits` | CPU 250m, 메모리 256Mi |

`image.digest`에 SHA-256 다이제스트를 지정하면 태그보다 우선합니다. 전체 기본값은 [values.yaml](values.yaml)에 있습니다.

## 로컬 클러스터에 배포하기

아래 예시는 Docker와 kind를 쓰고, 현재 kubectl 컨텍스트가 로컬 클러스터 `kind`를 가리킨다고 가정합니다. 다른 클러스터라면 각 노드가 접근할 수 있는 레지스트리에 이미지를 올리고 `image.repository`와 `image.tag`를 지정하세요.

```sh
docker build -t report-api:0.1.0 service
kind load docker-image report-api:0.1.0 --name kind
helm upgrade --install catalog charts/report-api \
  --namespace demo --create-namespace --wait
kubectl -n demo port-forward service/catalog 8080:80
```

다른 터미널에서 `curl http://127.0.0.1:8080/readyz`로 응답을 확인합니다. 확인이 끝나면 포트 포워딩을 종료하고 `helm uninstall catalog --namespace demo`로 릴리스를 정리합니다.
