# Amazon EKS 실습 환경

[네트워크](network.tf), [IAM](iam.tf), [EKS](eks.tf)를 함께 구성합니다. 기본 리전은 서울(`ap-northeast-2`)입니다. VPC 모듈 6.7.0과 EKS 모듈 21.25.0을 사용합니다.

| 항목 | 기본 설정 |
| --- | --- |
| 네트워크 | 가용 영역 두 곳에 퍼블릭 서브넷과 프라이빗 서브넷을 한 쌍씩 생성 |
| 노드 | `infra`와 `app` 그룹에 `t3.large` 한 대씩 고정, `workload` 라벨로 구분 |
| 외부 연결 | 노드를 퍼블릭 서브넷에 두고 공인 IP 할당, NAT 게이트웨이 생략 |
| API 서버 | 프라이빗 엔드포인트 사용, 클러스터 생성자에게 관리자 권한 부여 |
| 로그 | `audit`와 `authenticator`를 CloudWatch에 7일간 보관 |

VPC CNI의 `aws-node` 서비스 계정에는 Pod Identity로 IAM 역할을 연결합니다. [IAM 설정](iam.tf)에서 생성 순서를 지정해 클러스터, 노드, CNI 역할에 정책을 먼저 연결한 뒤 EKS 모듈이 각 역할을 사용하도록 했습니다.

## 로컬 검사

저장소 루트에서 `make terraform`을 실행하면 파일 형식을 검사하고 초기화한 뒤 `terraform validate`와 `terraform test`를 실행합니다. CI는 Terraform 1.17.3을 사용합니다. 모듈과 공급자를 내려받으려면 인터넷 연결이 필요합니다.

[테스트](tests/config.tftest.hcl)는 역할 이름에 클러스터 이름이 들어가는지, 56자를 넘는 클러스터 이름을 거부하는지 확인합니다. AWS 공급자와 모듈 출력을 테스트용으로 대체하므로 AWS 계정 없이 실행할 수 있습니다.

## 실제 환경에 맞출 항목

- [변수 예시](terraform.tfvars.example)의 프로필과 클러스터 이름을 지정합니다. 가용 영역은 리전 이름에 `a`와 `c`를 붙여 구성합니다. 대상 리전의 가용 영역, Kubernetes 버전과 CIDR 중복을 확인하세요.
- API 서버에 접속하려면 VPC로 연결되는 네트워크가 필요합니다. 공개본에서 퍼블릭 엔드포인트를 껐습니다.
- IAM 역할 이름 앞에 클러스터 이름을 붙였습니다. 기존 상태에 적용하면 역할이나 연결된 리소스가 교체될 수 있습니다.
- [보고서 서비스](../../../gitops/)를 EKS에도 배포하려면 [Deployment](../../../gitops/apps/internal-report-service/deployment.yaml)의 노드 선택 조건을 확인하세요. kubeadm에서는 `node-role.kubernetes.io/app` 값이 빈 문자열인 노드를 지정했고, 이 구성에서는 앱 노드에 `workload=app` 라벨을 붙입니다.

실제 리소스를 만들면 EKS, EC2, 공인 IPv4와 로그 저장 등에 비용이 발생합니다. 상태 파일과 [출력값](outputs.tf)에는 환경 식별자가 포함됩니다.
