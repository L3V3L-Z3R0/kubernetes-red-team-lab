# Kubernetes 감사 정책

[감사 정책](k8s_audit_policy_report_redteam.yaml)은 내부 보고서 서비스 실습에서 사용한 설정을 바탕으로 작성했습니다. 공개본의 `reports/report-api`와 `operations/ops-reader`는 예시 네임스페이스와 서비스 계정입니다. [보고서 앱 매니페스트](../../../gitops/apps/internal-report-service/)를 적용해도 이 두 계정은 생성되지 않습니다.

원래 실습에서는 일부 변경 요청을 `Request` 수준으로 기록했습니다. 요청 본문에 앱 설정값이 담길 수 있어 공개본은 `Metadata` 수준으로 제한합니다. 메타데이터에도 사용자 이름과 요청 경로가 남으므로 로그 원본은 따로 관리합니다.

규칙은 위에서부터 처음 일치하는 항목을 적용합니다. 마지막 규칙이 `None`이므로 앞선 규칙에 해당하지 않는 요청은 기록에서 빠집니다. 기존 정책이 있다면 필요한 기록이 유지되는지 규칙 순서를 함께 확인하세요.

`kube-apiserver`는 시작할 때 `--audit-policy-file`로 지정한 파일을 읽습니다. 실습에서는 컨트롤 플레인 노드에 파일을 두고 API 서버의 정적 파드에 마운트했습니다.

## kubeadm 설정

아래 YAML은 감사 로그와 관련된 부분만 발췌했습니다. 기존 API 서버 매니페스트의 다른 옵션과 볼륨은 그대로 둡니다. 변경하면 API 서버가 재시작되므로 원본은 정적 파드 디렉터리 밖에 백업해 두세요.

### 1. 컨트롤 플레인 노드에 정책 파일 복사

컨트롤 플레인 노드에서 정책 파일이 있는 디렉터리로 이동한 뒤 실행합니다.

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

컨트롤 플레인 노드에서 `jq`로 새 로그를 한 건씩 읽을 수 있습니다.

```bash
sudo tail -f /var/log/kubernetes/audit/audit.log | jq .
```
