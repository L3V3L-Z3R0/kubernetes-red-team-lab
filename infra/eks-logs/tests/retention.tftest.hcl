mock_provider "aws" {}

variables {
  cluster_name = "catalog-demo"
}

run "default_retention_and_destination" {
  command = plan
  assert {
    condition     = output.log_group_name == "/aws/eks/catalog-demo/cluster"
    error_message = "The name must match the EKS control plane destination."
  }
  assert {
    condition     = aws_cloudwatch_log_group.control_plane.retention_in_days == 30 && aws_cloudwatch_log_group.control_plane.skip_destroy
    error_message = "Default to 30 days and retain the log group on removal."
  }
}

run "shorter_retention" {
  command = plan
  variables {
    retention_days = 7
  }
  assert {
    condition     = aws_cloudwatch_log_group.control_plane.retention_in_days == 7
    error_message = "A supported retention override must reach the resource."
  }
}

run "reject_indefinite_retention" {
  command = plan
  variables {
    retention_days = 0
  }
  expect_failures = [var.retention_days]
}

run "reject_invalid_cluster_name" {
  command = plan
  variables {
    cluster_name = "invalid/name"
  }
  expect_failures = [var.cluster_name]
}
