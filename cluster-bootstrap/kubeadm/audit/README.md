# Kubernetes 감사 정책

`k8s_audit_policy_report_redteam.yaml`은 내부 보고서 서비스에서 사용한 API 서버 감사 정책입니다. 공개본에서는 서비스 계정을 `reports/report-api`와 `operations/ops-reader`로 바꿨습니다. 두 이름은 예시입니다.

원래 실습에서는 일부 변경 요청을 `Request` 수준으로 기록했습니다. 요청 본문에 앱 설정값이 담길 수 있어 공개본은 `Metadata` 수준으로 제한합니다. 메타데이터에도 사용자 이름과 요청 경로가 남으므로 로그 원본은 따로 관리합니다.

이 파일은 실습 범위 밖의 이벤트를 기록하지 않습니다. 기존 감사 정책이 있는 클러스터에서는 필요한 규칙과 순서를 먼저 검토하세요.

`kube-apiserver`는 시작할 때 `--audit-policy-file`로 지정한 파일을 읽습니다. 이 클러스터에서는 컨트롤 플레인 노드에 파일을 두고 정적 파드에 마운트했습니다. 이 때문에 정책을 클러스터 초기 설정과 함께 관리합니다.

## kubeadm 설정

아래는 실습에 사용한 설정 일부입니다. 기존 API 서버 매니페스트에서 다른 옵션과 볼륨은 유지합니다. 변경하면 API 서버가 재시작되므로 복구할 수 있는 사본을 먼저 준비하세요.

### 1. 컨트롤 플레인 노드에 정책 파일 복사
```bash
sudo mkdir -p /etc/kubernetes/audit
sudo cp k8s_audit_policy_report_redteam.yaml /etc/kubernetes/audit/audit-policy.yaml
```

### 2. API 서버 매니페스트 수정

`/etc/kubernetes/manifests/kube-apiserver.yaml`에 옵션과 볼륨을 추가합니다.

```yaml
spec:
  containers:
  - command:
    - kube-apiserver
    # --- 추가 설정 시작 ---
    - --audit-policy-file=/etc/kubernetes/audit/audit-policy.yaml
    - --audit-log-path=/var/log/kubernetes/audit/audit.log
    - --audit-log-maxage=10
    - --audit-log-maxbackup=5
    - --audit-log-maxsize=100
    # --- 추가 설정 끝 ---
    volumeMounts:
    - mountPath: /etc/kubernetes/audit
      name: audit-policy
      readOnly: true
    - mountPath: /var/log/kubernetes/audit
      name: audit-log
      readOnly: false
  volumes:
  - name: audit-policy
    hostPath:
      path: /etc/kubernetes/audit
      type: DirectoryOrCreate
  - name: audit-log
    hostPath:
      path: /var/log/kubernetes/audit
      type: DirectoryOrCreate
```

파일을 저장하면 API 서버 파드가 다시 시작됩니다. 감사 로그는 `/var/log/kubernetes/audit/audit.log`에 기록됩니다.

## 감사 로그 확인

```bash
sudo tail -f /var/log/kubernetes/audit/audit.log | jq .
```
