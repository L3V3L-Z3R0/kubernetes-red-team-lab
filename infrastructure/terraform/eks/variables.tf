variable "region" {
  type    = string
  default = "ap-northeast-2"
}

variable "aws_profile" {
  type        = string
  description = "aws configure sso로 만든 AWS CLI profile 이름"
}

variable "cluster_name" {
  type    = string
  default = "example-eks"

  # The longest IAM role suffix is "-vpc-cni". IAM role names allow 64 characters.
  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9_-]{0,55}$", var.cluster_name))
    error_message = "Use 1 to 56 letters, digits, underscores or hyphens, starting with a letter or digit."
  }
}

variable "kubernetes_version" {
  type    = string
  default = "1.36"
}

variable "infra_instance_type" {
  type    = string
  default = "t3.large"
}

variable "app_instance_type" {
  type    = string
  default = "t3.large"
}
