# hello-kubeadm

단일 YAML로 배포하던 예제 앱을 Helm 차트로 옮겼습니다. Deployment와 Service의 공통 설정은 `templates/`에 두고, 복제본 수와 서비스 유형, 포트, 리소스 제한은 환경별로 지정합니다.

이미지 태그는 고정했습니다. 앱 전용 ServiceAccount를 사용하고 토큰 자동 마운트는 껐습니다.

- [팀 환경 설정](../../environments/team-lab/hello-kubeadm-values.yaml)
- [설치와 롤백 테스트 기록](../../../docs/experiments/helm-hello-kubeadm.md)

## 1. 정적 검증

저장소 루트에서 실행합니다.

```bash
helm lint gitops/apps/hello-kubeadm \
  -f gitops/environments/team-lab/hello-kubeadm-values.yaml

helm template hello-kubeadm gitops/apps/hello-kubeadm \
  --namespace helm-study
```

생성될 YAML은 `helm template`으로 미리 볼 수 있습니다. 이 명령은 클러스터를 변경하지 않습니다.

## 2. 테스트용 네임스페이스 확인

`kubeadm-study`에 직접 만든 리소스는 Helm이 자동으로 관리하지 않습니다. 기존 앱을 그대로 두고 `helm-study`에서 차트를 테스트합니다.

```bash
kubectl get all -n kubeadm-study
kubectl get namespace helm-study
```

## 3. 설치

```bash
helm upgrade --install hello-kubeadm gitops/apps/hello-kubeadm \
  --namespace helm-study \
  --create-namespace \
  --wait \
  --timeout 3m
```

## 4. 검증

```bash
helm list -n helm-study
helm status hello-kubeadm -n helm-study

kubectl get pods,services,deployments,replicasets \
  -n helm-study \
  -o wide

kubectl get endpointslices \
  -n helm-study \
  -l kubernetes.io/service-name=hello-kubeadm \
  -o wide
```

기본 서비스 유형은 `ClusterIP`입니다. 별도 터미널에서 포트 포워딩을 실행합니다.

```bash
kubectl port-forward -n helm-study service/hello-kubeadm 8080:8080
```

클라이언트에서 응답을 확인합니다.

```bash
curl http://127.0.0.1:8080
```

## 5. 복제본 수 변경과 롤백

복제본 수를 2개에서 3개로 바꿉니다.

```bash
helm upgrade hello-kubeadm gitops/apps/hello-kubeadm \
  --namespace helm-study \
  --set replicaCount=3 \
  --wait \
  --timeout 3m

kubectl get deployment,pods -n helm-study -o wide
helm history hello-kubeadm -n helm-study
```

아래 예제에서는 첫 설치 버전인 리비전 1로 돌아갑니다. 배포 이력이 더 있다면 먼저 `helm history`에서 복구할 리비전을 확인하세요.

```bash
helm rollback hello-kubeadm 1 \
  --namespace helm-study \
  --wait \
  --timeout 3m

kubectl get deployment,pods -n helm-study -o wide
helm history hello-kubeadm -n helm-study
```

기존 리소스 정리와 팀 환경의 NodePort 적용은 `kubeadm-study`를 Helm으로 이전하기로 정한 뒤에 진행합니다.

## 6. 삭제

```bash
helm uninstall hello-kubeadm -n helm-study
kubectl delete namespace helm-study
```

네임스페이스 자체를 삭제할 때는 다른 리소스가 남아 있는지 먼저 확인하세요.
