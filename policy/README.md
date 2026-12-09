# Deployment의 서비스 계정 토큰 자동 마운트 검사

예제 API는 Kubernetes API를 호출하지 않습니다. 그래서 [Helm 차트](../charts/report-api/templates/deployment.yaml)의 파드 템플릿에서 `automountServiceAccountToken`을 `false`로 지정했습니다. 차트를 수정하다 이 설정을 빠뜨려도 CI에서 확인할 수 있도록 [Kyverno 정책](require-explicit-automount.yaml)을 만들었습니다.

이 정책은 공개 예제를 위해 새로 작성했습니다. 대상은 `security.example.com/token-policy=enabled` 라벨이 붙은 네임스페이스에서 생성하거나 수정하는 `apps/v1` Deployment입니다.

## 로컬 테스트

저장소 루트에서 실행합니다. 클러스터 연결이나 이미지 빌드는 필요 없습니다. Kyverno CLI 1.20.0, Helm 4.3.3, Python 3으로 확인했습니다.

```sh
kyverno test policy/ --require-tests --warnings-as-errors
bash policy/check-chart.sh
```

첫 명령은 [테스트 입력](tests/deployments.yaml)과 [네임스페이스 라벨](tests/namespaces.yaml)을 읽어 실제 판정을 [기대값](tests/kyverno-test.yaml)과 비교합니다.

| Deployment | 네임스페이스 | 자동 마운트 설정 | 기대 판정 |
| --- | --- | --- | --- |
| explicit-off | reports | `false` | pass |
| explicit-on | reports | `true` | fail |
| omitted | reports | 생략 | fail |
| outside-scope | general | 생략 | skip |

네 가지 판정이 모두 예상과 일치하면 CLI에 테스트 4건이 통과한 것으로 표시됩니다. 필드를 생략한 경우에도 위반으로 처리하는 이유는 ServiceAccount의 기본값이 바뀌어도 앱의 동작을 일정하게 유지하기 위해서입니다.

두 번째 명령은 차트에서 Deployment를 렌더링해 같은 정책으로 검사합니다. 네임스페이스가 일치하지 않으면 평가 건수가 0이어도 CLI가 성공할 수 있습니다. [검사 스크립트](check-chart.sh)는 결과에 `reports/report-api`가 정확히 한 번 나타나고 판정이 `pass`인 경우에만 성공합니다.

## 클러스터에 적용할 때

[Kyverno ValidatingPolicy](https://kyverno.io/docs/policy-types/validating-policy/)의 `policies.kyverno.io/v1`을 지원하는 클러스터가 필요합니다. 정책 파일은 `Audit`으로 시작하므로 위반 항목을 기록하고 요청은 허용합니다.

실제 적용 전에는 대상 네임스페이스의 앱이 Kubernetes API를 쓰는지 확인합니다. 감사 결과를 검토한 뒤 차단이 필요하면 `validationActions`를 `[Deny]`로 바꾸고 정상 배포와 앱 상태를 확인합니다. 배포에 문제가 생기면 `[Audit]`으로 되돌린 뒤 실패한 배포를 다시 시도합니다.

여기서 확인한 범위는 Deployment 템플릿의 설정값과 정책 판정입니다. 클러스터에서의 요청 처리, 감사 기록 수집, 배포 후 앱 동작은 별도로 확인해야 합니다.
