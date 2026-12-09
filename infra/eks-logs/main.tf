terraform {
  required_version = ">= 1.7, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

variable "cluster_name" {
  description = "Name of the EKS cluster whose control plane writes to this group."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,99}$", var.cluster_name))
    error_message = "Use a valid EKS cluster name (1–100 characters)."
  }
}

variable "retention_days" {
  description = "Retention periods offered by this example, in days."
  type        = number
  default     = 30
  nullable    = false

  validation {
    condition     = contains([7, 14, 30, 60, 90], var.retention_days)
    error_message = "Choose 7, 14, 30, 60 or 90 days."
  }
}

resource "aws_cloudwatch_log_group" "control_plane" {
  name              = "/aws/eks/${var.cluster_name}/cluster"
  retention_in_days = var.retention_days
  skip_destroy      = true

  tags = {
    Component = "eks-control-plane"
    ManagedBy = "Terraform"
  }
}

output "log_group_name" {
  description = "CloudWatch log group used by EKS control plane logging."
  value       = aws_cloudwatch_log_group.control_plane.name
}
