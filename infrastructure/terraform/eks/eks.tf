module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "21.25.0"

  name               = var.cluster_name
  kubernetes_version = var.kubernetes_version

  authentication_mode = "API"

  enable_cluster_creator_admin_permissions = true

  endpoint_public_access  = false
  endpoint_private_access = true

  enabled_log_types = [
    "audit",
    "authenticator"
  ]

  cloudwatch_log_group_retention_in_days = 7

  control_plane_egress_mode = "AWS_MANAGED"

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.public_subnets

  create_iam_role = false
  iam_role_arn    = terraform_data.eks_cluster_role_ready.output

  addons = {
    eks-pod-identity-agent = {
      before_compute = true
    }

    vpc-cni = {
      before_compute = true

      pod_identity_association = [
        {
          role_arn        = terraform_data.vpc_cni_role_ready.output
          service_account = "aws-node"
        }
      ]
    }

    coredns = {}

    kube-proxy = {}
  }

  eks_managed_node_groups = {
    infra = {
      name = "infra-node-group"

      subnet_ids = module.vpc.public_subnets

      ami_type       = "AL2023_x86_64_STANDARD"
      instance_types = [var.infra_instance_type]

      min_size     = 1
      max_size     = 1
      desired_size = 1

      labels = {
        workload = "infra"
      }

      create_iam_role = false
      iam_role_arn    = terraform_data.eks_node_role_ready.output
    }

    app = {
      name = "app-node-group"

      subnet_ids = module.vpc.public_subnets

      ami_type       = "AL2023_x86_64_STANDARD"
      instance_types = [var.app_instance_type]

      min_size     = 1
      max_size     = 1
      desired_size = 1

      labels = {
        workload = "app"
      }

      create_iam_role = false
      iam_role_arn    = terraform_data.eks_node_role_ready.output
    }
  }

  tags = {
    Project   = var.cluster_name
    ManagedBy = "Terraform"
  }
}
