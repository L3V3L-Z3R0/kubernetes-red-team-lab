# hello-kubeadm을 Helm 차트로 옮기기

2026년 8월 24일, kubeadm 학습 클러스터에서 [예제 차트](../../gitops/apps/hello-kubeadm/README.md)를 테스트했습니다. 처음에는 YAML 한 파일에 모든 설정을 넣었습니다. Argo CD에서도 같은 차트를 쓰기 위해 공통 템플릿과 환경별 값을 분리했습니다.

## 바뀐 점

| 구분 | 기존 YAML | Helm 차트 |
|---|---|---|
| 공통 구조 | YAML에 직접 작성 | `templates/`에서 관리 |
| 환경별 값 | YAML 직접 수정 | 별도 설정 파일로 분리 |
| 변경 이력 | Git 커밋 | Git 커밋과 Helm 릴리스 이력 |
| 배포 | `kubectl apply` | `helm upgrade --install` |
| 되돌리기 | 이전 YAML 재적용 | `helm rollback` 사용 가능 |

## 테스트 구성

Deployment, Service, ServiceAccount를 하나씩 만들었습니다. 기본 설정은 파드 2개와 `ClusterIP`입니다. [팀 설정](../../gitops/environments/team-lab/hello-kubeadm-values.yaml)을 적용하면 서비스 유형이 `NodePort`로 바뀝니다. 서비스 포트는 8080이고 노드 포트는 30080입니다.

기존 `kubeadm-study`는 그대로 두고 `helm-study`에서 설치, 변경, 롤백을 차례로 확인했습니다.

## 확인에 사용한 명령

```bash
helm lint gitops/apps/hello-kubeadm \
  -f gitops/environments/team-lab/hello-kubeadm-values.yaml

helm list -n helm-study
helm history hello-kubeadm -n helm-study

kubectl get pods,services,deployments,replicasets \
  -n helm-study \
  -o wide

kubectl get endpointslices \
  -n helm-study \
  -l kubernetes.io/service-name=hello-kubeadm \
  -o wide
```

## 결과

정적 검사에는 Helm v4.2.0을 사용했습니다. 서버에서 배포를 확인할 때 쓴 버전은 Helm v4.2.4와 Kubernetes v1.35.7입니다. `helm lint`를 통과했고 `helm template` 출력에 세 리소스가 모두 포함됐습니다.

| 작업 | Helm 리비전 | 준비된 파드 |
| --- | --- | --- |
| 처음 설치 | 1 | 2개 |
| `replicaCount`를 3으로 변경 | 2 | 3개 |
| 리비전 1의 설정으로 롤백 | 3 | 2개 |

롤백 후에는 처음 설정으로 돌아갔고 이력에는 리비전 3이 추가됐습니다. EndpointSlice에 파드 주소 두 개가 등록된 것도 확인했습니다.

처음 워커 노드에서 포트 포워딩을 시도했을 때는 kubeconfig가 없어 API 서버에 연결하지 못했습니다. kubeconfig가 설정된 컨트롤 플레인 노드에서 다시 실행하고 같은 노드의 로컬 포트로 요청을 보내 HTTP 응답을 확인했습니다.

## 설정 시 주의할 점

- 실제 노드 주소, kubeconfig, 토큰과 Secret 값은 커밋하지 않습니다.
- NodePort는 허가된 내부 실습망에서만 사용합니다.
- ServiceAccount 토큰의 자동 마운트를 끕니다. 이미지 태그를 고정하고 CPU와 메모리에 각각 요청량과 상한을 지정합니다.
