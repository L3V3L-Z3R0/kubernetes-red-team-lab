# hello-kubeadm

Kubernetes 테스트 이미지 `agnhost`를 사용하는 HTTP 예제입니다. 처음에는 YAML 한 파일로 배포했고 이후 Helm 차트로 옮겼습니다. Deployment와 Service의 공통 설정은 `templates/`에 두고, 복제본 수와 서비스 유형, 포트, 리소스 제한은 환경별로 지정합니다.

이미지 태그는 고정했습니다. 앱 전용 ServiceAccount를 사용하고 토큰 자동 마운트는 껐습니다.

- [팀 환경 설정](../../environments/team-lab/hello-kubeadm-values.yaml)
- [설치와 롤백 테스트 기록](../../../docs/experiments/helm-hello-kubeadm.md)

## 1. 정적 검증

저장소 루트에서 실행합니다. 첫 명령은 팀 설정을 적용해 차트를 검사합니다. 두 번째 명령은 아래 설치 예제와 같은 기본 설정으로 YAML을 출력합니다.

```bash
helm lint gitops/apps/hello-kubeadm \
  -f gitops/environments/team-lab/hello-kubeadm-values.yaml

helm template hello-kubeadm gitops/apps/hello-kubeadm \
  --namespace helm-study
```

두 명령 모두 클러스터에 리소스를 만들지 않습니다. 기본 설정은 `ClusterIP`이고, 팀 설정은 내부 실습망에서 사용한 `NodePort`입니다.

## 2. 테스트용 네임스페이스 확인

기존 실습에서는 수동으로 만든 앱을 `kubeadm-study`에 남겨 두고 `helm-study`에서 차트를 테스트했습니다. 새 클러스터에서는 설치 명령의 `--create-namespace` 옵션이 `helm-study`를 만듭니다. 이미 같은 이름의 네임스페이스가 있다면 사용 중인 리소스를 먼저 확인하세요.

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

포트 포워딩을 실행한 컴퓨터에서 터미널을 하나 더 열고 요청을 보냅니다. `/hostname`은 요청을 처리한 파드 이름을 반환합니다.

```bash
curl http://127.0.0.1:8080/hostname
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

새로 설치한 릴리스라면 첫 설정이 리비전 1입니다. 같은 이름으로 배포한 이력이 있다면 위의 `helm history` 출력에서 복구할 리비전을 고르세요. 롤백도 이력에 새 리비전으로 남습니다.

```bash
helm rollback hello-kubeadm 1 \
  --namespace helm-study \
  --wait \
  --timeout 3m

kubectl get deployment,pods -n helm-study -o wide
helm history hello-kubeadm -n helm-study
```

## 6. 삭제

```bash
helm uninstall hello-kubeadm -n helm-study
```

이 실습을 위해 네임스페이스를 따로 만들었고 다른 리소스가 남아 있지 않을 때만 네임스페이스까지 삭제합니다.

```bash
kubectl delete namespace helm-study
```
