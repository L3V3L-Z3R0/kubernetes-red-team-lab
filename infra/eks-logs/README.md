# EKS 제어 영역 로그 보관

EKS가 제어 영역 로그를 보내는 CloudWatch 로그 그룹의 이름과 보관 기간을 Terraform으로 관리합니다. 클러스터 생성과 로그 유형 선택은 이 모듈의 범위 밖입니다.

기본 보관 기간은 30일입니다. 이 예제에서는 7, 14, 30, 60, 90일 중 하나를 선택할 수 있습니다. 기간을 줄이면 오래된 로그가 삭제될 수 있습니다.

`skip_destroy = true`로 설정했습니다. Terraform에서 리소스를 제거해도 AWS에 로그 그룹이 남으므로 보관 비용과 정리 책임을 확인해야 합니다. 같은 이름의 로그 그룹이 이미 있다면 기존 리소스의 관리 주체부터 확인하세요.

## 로컬 검증

저장소 루트에서 실행합니다. Terraform 1.7 이상이 필요하며, 처음에는 AWS 공급자를 다운로드합니다.

```sh
terraform -chdir=infra/eks-logs init -backend=false
terraform -chdir=infra/eks-logs validate
terraform -chdir=infra/eks-logs test
```

테스트는 모의 공급자로 계획을 검사합니다. AWS 계정 없이 이름 규칙, 기본 보관 기간, 기간 변경, 잘못된 입력을 확인합니다. 실제 로그 수집 여부는 별도 검증이 필요합니다.

[AWS의 EKS 제어 영역 로그 문서](https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html)에서 로그 유형과 전달 방식을 확인할 수 있습니다.
