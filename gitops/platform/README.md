# Falco

[Falco 차트](falco/)에 기본 설정과 탐지 규칙을 두었습니다. [Argo CD Application](../bootstrap/argocd/)은 차트를 렌더링할 때 [팀 설정](../environments/team-lab/falco-values.yaml)을 기본값보다 우선해 적용합니다.

차트 버전을 변경한 이유와 배포 중 발생한 오류는 [트러블슈팅 기록](../../docs/reports/falco-gitops-troubleshooting-report.md)에 정리했습니다.
