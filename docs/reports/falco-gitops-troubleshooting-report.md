# Falco 배포 중 겪은 문제

Ubuntu 24.04 기반 AWS 노드에서 Falco를 Argo CD로 옮기며 겪은 문제를 정리했습니다. 당시 커널 버전은 `7.0.0-1011-aws`와 `7.0.0-1012-aws`였습니다.

API 호출은 Kubernetes 감사 로그에, 컨테이너에서 발생한 이벤트는 Falco 로그에 남겼습니다.

| 경로 | 관리하는 설정 |
| --- | --- |
| `cluster-bootstrap/kubeadm/audit/` | API 서버가 시작할 때 읽는 감사 정책 |
| `gitops/platform/falco/` | Falco 차트, 설정값, 탐지 규칙 |
| `gitops/bootstrap/argocd/` | Falco를 관리하는 Argo CD Application |

## Argo CD가 저장소를 읽지 못한 문제

`platform-falco`를 등록할 때 `InvalidSpecError`와 `SSH_AUTH_SOCK not-specified`가 표시됐습니다. 비공개 저장소의 인증정보가 Argo CD에 등록돼 있지 않았습니다. 저장소 연결 설정을 마친 뒤 다시 확인했습니다.

## 기존 Falco와 새 배포가 겹친 문제

새로 뜬 파드가 `1/2 CrashLoopBackOff` 상태로 재시작을 반복했습니다. 클러스터에 수동으로 설치했던 Falco 파드 세 개가 남아 있었습니다. 두 배포가 같은 노드에서 겹쳐 기존 Helm 릴리스(`falco` 네임스페이스의 `falco`)를 정리했습니다.

## Redis 파드가 Pending에 머문 문제

Argo CD에는 `Degraded`가 표시됐고 Falcosidekick UI의 Redis 파드는 볼륨을 할당받지 못했습니다. 클러스터에 요청을 충족하는 볼륨이나 동적 프로비저닝 설정이 없었습니다.

이 환경에서는 웹 UI를 쓰지 않기로 했습니다. `gitops/platform/falco/values.yaml`에서 `falcosidekick.webui.enabled`를 껐고 남은 Redis 리소스를 정리했습니다.

## 커널에 맞는 드라이버를 찾지 못한 문제

`ebpf`를 선택하자 `falco-driver-loader`가 초기화 중에 중단됐습니다. 당시 다운로드 서버에는 해당 커널용 드라이버가 없어 HTTP 404가 반환됐습니다. 노드에도 커널 헤더와 컴파일러가 없어 로컬 빌드가 실패했습니다. 이후 `modern_ebpf`로 바꿔 테스트했습니다.

## 드라이버 변경 후 초기화 오류

드라이버를 바꾼 뒤에도 `scap_init` 오류가 났습니다. 노드에는 BTF 파일이 있었고 컨테이너에서는 해당 경로가 보이지 않았습니다.

당시에는 호스트 경로를 직접 마운트하고 권한을 넓혀 확인했습니다. 이후 차트를 업데이트하면서 공개 설정에서는 이 임시 조치를 뺐습니다.

## 동기화 후에도 이전 파드가 남은 문제

Argo CD는 동기화가 끝났다고 표시했습니다. 재시작을 반복하던 파드의 생성 시각을 대조해 보니 동기화 전에 생성된 파드였습니다. 당시에는 이 파드를 다시 생성한 뒤 상태를 확인했습니다.

## 차트 업데이트 결과

처음에는 차트 4.8.0과 Falco 0.38.2를 썼습니다. 이후 차트를 9.1.0으로 올리면서 Falco도 0.44.1로 바뀌었습니다. 새 차트에서는 `driver.sysfsMountPath`에 `/sys/kernel`을 지정했습니다. 이 조합에서 드라이버가 초기화됐고 기존 사용자 정의 규칙과 Falcosidekick 설정을 계속 쓸 수 있었습니다.

업데이트 후에는 클러스터 구성 요소의 정상 동작에서도 알림이 반복됐습니다. 실습 중 수집한 로그를 확인하고 해당 환경에 맞게 규칙을 조정했습니다.

## 공개 설정에서 달라진 점

[공개 차트](../../gitops/platform/falco/README.md)는 이벤트를 외부로 보내는 설정을 껐고 실습망 주소를 사용한 규칙은 제외했습니다. 당시 관측 결과는 원래 클러스터에서 확인한 내용입니다. 공개 차트의 정적 검사만으로 다른 노드의 커널 호환성까지 확인할 수는 없습니다.
