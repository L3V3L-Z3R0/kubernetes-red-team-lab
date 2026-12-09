# Check the root configuration without creating AWS resources.
mock_provider "aws" {
  mock_data "aws_iam_policy_document" {
    defaults = {
      json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}"
    }
  }
}

override_module {
  target = module.vpc
  outputs = {
    vpc_id          = "example-vpc"
    public_subnets  = ["public-a", "public-c"]
    private_subnets = ["private-a", "private-c"]
  }
}

override_module {
  target = module.eks
  outputs = {
    cluster_name     = "example-eks"
    cluster_endpoint = "https://cluster.example.invalid"
  }
}

variables {
  aws_profile  = "example"
  cluster_name = "example-eks"
}

run "scope_role_names_to_cluster" {
  command = plan

  assert {
    condition = (
      aws_iam_role.eks_cluster.name == "example-eks-cluster" &&
      aws_iam_role.eks_node.name == "example-eks-nodes" &&
      aws_iam_role.vpc_cni.name == "example-eks-vpc-cni"
    )
    error_message = "Cluster, node and CNI roles should be distinct and scoped to this cluster."
  }
}

run "role_name_length_limit" {
  command = plan
  variables {
    cluster_name = "abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz12345"
  }
  expect_failures = [var.cluster_name]
}
