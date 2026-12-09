# Falco 배포 중 겪은 문제

AWS의 Ubuntu 24.04 노드에서 수동으로 설치했던 Falco를 Argo CD로 관리하기 시작하면서 몇 가지 문제가 생겼습니다. 당시 커널 버전은 `7.0.0-1011-aws`와 `7.0.0-1012-aws`였습니다.

API 호출은 Kubernetes 감사 로그에, 컨테이너에서 발생한 이벤트는 Falco 로그에 남겼습니다.

| 경로 | 관리하는 설정 |
| --- | --- |
| [cluster-bootstrap/kubeadm/audit/](../../cluster-bootstrap/kubeadm/audit/) | API 서버가 시작할 때 읽는 감사 정책 |
| [gitops/platform/falco/](../../gitops/platform/falco/) | Falco 차트, 설정값, 탐지 규칙 |
| [gitops/bootstrap/argocd/](../../gitops/bootstrap/argocd/) | Falco를 관리하는 Argo CD Application |

## Argo CD 저장소 연결 오류

`platform-falco`를 등록할 때 `InvalidSpecError`와 `SSH_AUTH_SOCK not-specified`가 표시됐습니다. 비공개 저장소의 인증정보가 Argo CD에 등록돼 있지 않았습니다. 저장소 연결 설정을 마친 뒤 다시 확인했습니다.

## 같은 노드에 남아 있던 이전 릴리스

새 파드가 재시작을 반복했습니다. 준비된 컨테이너는 두 개 중 하나였고 상태는 `CrashLoopBackOff`였습니다. 클러스터에 수동으로 설치했던 Falco 파드 세 개가 남아 있었습니다. 두 배포가 같은 노드에서 겹쳐 기존 Helm 릴리스(`falco` 네임스페이스의 `falco`)를 정리했습니다.

## Redis 볼륨 할당 지연

Argo CD에는 `Degraded`가 표시됐고 Falcosidekick UI의 Redis 파드는 볼륨을 할당받지 못했습니다. 클러스터에 요청을 충족하는 볼륨이나 동적 프로비저닝 설정이 없었습니다.

이 환경에서는 웹 UI를 쓰지 않기로 했습니다. `gitops/platform/falco/values.yaml`에서 `falcosidekick.webui.enabled`를 껐고 남은 Redis 리소스를 정리했습니다.

## 커널 드라이버 다운로드 실패

`ebpf`를 선택하자 `falco-driver-loader`가 초기화 중에 중단됐습니다. 해당 커널용 드라이버를 내려받는 요청에 서버가 HTTP 404를 반환했습니다. 노드에도 커널 헤더와 컴파일러가 없어 로컬 빌드가 실패했습니다. 이후 `modern_ebpf`로 바꿔 테스트했습니다.

## 드라이버 변경 후 초기화 오류

드라이버를 바꾼 뒤에도 `scap_init` 오류가 났습니다. 노드에 있는 BTF 파일의 경로가 컨테이너에서는 보이지 않았습니다.

당시에는 호스트 경로를 직접 마운트하고 권한을 넓혀 확인했습니다. 공개 차트에서는 이때 추가한 마운트와 권한 설정을 뺐습니다.

## Argo CD 동기화 후에도 재시작이 이어진 이유

Argo CD에 동기화가 끝났다고 표시된 뒤에도 파드가 계속 재시작됐습니다. 생성 시각을 확인해 보니 이전 설정으로 만들어진 파드가 남아 있었습니다. 해당 파드를 다시 만든 뒤 상태를 확인했습니다.

## 차트 업데이트 결과

처음에는 차트 4.8.0과 Falco 0.38.2를 썼습니다. 이후 차트를 9.1.0으로 올리면서 Falco도 0.44.1로 바뀌었습니다. 새 차트에서는 `driver.sysfsMountPath`에 `/sys/kernel`을 지정했습니다. 이 조합에서 드라이버가 초기화됐고 기존 사용자 정의 규칙과 Falcosidekick 설정을 계속 쓸 수 있었습니다.

업데이트 후에는 클러스터 구성 요소의 정상 동작에서도 알림이 반복됐습니다. 실습 중 수집한 로그를 확인하고 해당 환경에 맞게 규칙을 조정했습니다.

## 공개 설정에서 달라진 점

[공개 차트](../../gitops/platform/falco/README.md)에서는 외부 알림을 끄고 실습망 주소에 의존하는 규칙을 제외했습니다. 위 결과는 당시 클러스터에서 확인했습니다. 다른 환경에서는 노드 커널과 드라이버의 호환성을 별도로 확인해야 합니다.
