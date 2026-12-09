module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "6.7.0"

  name = "${var.cluster_name}-vpc"
  cidr = "10.20.0.0/16"

  azs = [
    "${var.region}a",
    "${var.region}c"
  ]

  public_subnets = [
    "10.20.10.0/24",
    "10.20.20.0/24"
  ]

  private_subnets = [
    "10.20.110.0/24",
    "10.20.120.0/24"
  ]

  enable_nat_gateway = false

  map_public_ip_on_launch = true

  enable_dns_support   = true
  enable_dns_hostnames = true

  public_subnet_tags = {
    "kubernetes.io/role/elb" = "1"
  }

  private_subnet_tags = {
    "kubernetes.io/role/internal-elb" = "1"
  }

  tags = {
    Project   = var.cluster_name
    ManagedBy = "Terraform"
  }
}
