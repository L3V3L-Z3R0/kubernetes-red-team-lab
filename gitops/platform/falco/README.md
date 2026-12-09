# Falco

팀에서 관리하는 [falco-platform](Chart.yaml)은 공식 Falco 차트 9.1.0에 실습 환경의 설정과 규칙을 추가합니다. 기본 Falco 이미지 버전은 0.44.1입니다.

[작업 기록](../../../docs/reports/falco-gitops-troubleshooting-report.md)에 커널 드라이버 초기화 문제와 차트 버전을 올린 이유를 남겼습니다.

## 공개 설정

- 드라이버는 `modern_ebpf`를 사용합니다. 디버깅할 때 추가했던 호스트 마운트와 `privileged` 설정을 걷어내고 차트의 `leastPrivileged` 옵션을 켰습니다. 이 설정에서도 Falco 컨테이너에는 BPF 등 노드 수준의 권한이 필요합니다.
- [사용자 정의 규칙](rules/falco_report_redteam_rules.yaml) 8개를 남겼습니다. 파드 규칙의 예시 네임스페이스는 `reports`와 `operations`입니다. 실습망 주소에 의존하는 조건과 노드의 일반적인 HTTPS 통신을 API 호출로 분류하던 규칙은 뺐습니다.
- 기본 탐지 규칙은 유지합니다. 사용자 정의 알림에는 전체 명령줄과 사용자 이름을 출력하지 않습니다. 기본 규칙과 런타임 로그에는 민감한 정보가 남을 수 있습니다.
- Falcosidekick과 웹 UI는 꺼져 있어 외부로 알림을 보내지 않습니다.

Helm이 읽는 규칙은 [values.yaml](values.yaml)의 `falco.customRules`에 있습니다. 별도 파일을 수정했다면 이 값도 함께 바꿔야 합니다. [정적 테스트](../../../tests/test_observability.py)가 두 내용을 비교합니다.

## 렌더링 확인

저장소 루트에서 `make falco`를 실행하면 [Chart.lock](Chart.lock)에 지정된 공식 차트를 내려받고 [팀 설정](../../environments/team-lab/falco-values.yaml)으로 검사합니다. 생성된 매니페스트는 마지막 `helm template` 명령으로 볼 수 있습니다.

```sh
make falco
chart=gitops/platform/falco
values=gitops/environments/team-lab/falco-values.yaml
helm template platform-falco "$chart" -n falco -f "$values"
```

공개본에서는 매니페스트가 생성되고 두 파일의 규칙이 일치하는지 확인했습니다. 실제 노드에서는 커널 호환성, 메타데이터 수집, 규칙 로딩과 이벤트 수신을 별도로 확인해야 합니다.

## 로그 조회

[scripts/falco-watch.sh](scripts/falco-watch.sh)는 지정한 노드에서 실행 중인 Falco 파드의 텍스트 로그를 보여 줍니다. Bash, Python 3, kubectl과 `falco` 네임스페이스의 파드 및 로그 읽기 권한이 필요합니다.

```sh
bash gitops/platform/falco/scripts/falco-watch.sh example-worker 10m
```

`example-worker`를 실제 노드 이름으로 바꿔 실행하세요. 인수를 생략하면 `app` 노드의 최근 10분을 조회합니다. 지정한 시간 범위에서 마지막 100줄까지 보여 준 뒤 새 로그를 이어서 표시합니다. 화면에서는 반복되는 메타데이터 일부를 생략합니다. 파드가 교체되면 스크립트를 다시 실행하세요.
