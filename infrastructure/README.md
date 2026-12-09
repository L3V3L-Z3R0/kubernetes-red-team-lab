# 인프라

[Amazon EKS 실습 환경](terraform/eks/)의 VPC, 클러스터, 관리형 노드 그룹과 IAM 역할을 Terraform으로 관리합니다.

보고서 서비스를 배포했던 kubeadm 클러스터는 별도로 구축했습니다. 이 클러스터의 [감사 정책](../cluster-bootstrap/kubeadm/audit/)은 컨트롤 플레인 노드에서 관리합니다.
