# [AI] Week 15: VPC + public web server built from registry modules.

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

# [AI] Availability zones for whichever region var.region points at.
data "aws_availability_zones" "available" {
  state = "available"
}

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = ">= 5.0"

  name = "week15-vpc"

  # [AI] Not given in the assignment, but the module requires a VPC CIDR.
  # 10.0.0.0/16 contains all four /24 subnets from variables.tf.
  cidr = "10.0.0.0/16"

  azs             = data.aws_availability_zones.available.names
  public_subnets  = var.public_subnets
  private_subnets = var.private_subnets

  map_public_ip_on_launch = true

  # [AI] Explicitly off, per the assignment.
  enable_nat_gateway = false
  enable_vpn_gateway = false
}

# [AI] Registry submodule that ships port 80 ingress already defined.
module "web_sg" {
  source  = "terraform-aws-modules/security-group/aws//modules/http-80"
  version = ">= 5.0"

  name   = "web-sg"
  vpc_id = module.vpc.vpc_id

  ingress_cidr_ipv4 = { "0.0.0.0/0" = "0.0.0.0/0" }
}

data "aws_ami" "amazon_linux" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["amzn2-ami-hvm-*-x86_64-gp2"]
  }
}

module "web_server" {
  source  = "terraform-aws-modules/ec2-instance/aws"
  version = ">= 5.0"

  name                   = "kai-web-server"
  ami                    = data.aws_ami.amazon_linux.id
  instance_type          = "t2.micro"
  subnet_id              = module.vpc.public_subnets[0]
  vpc_security_group_ids = [module.web_sg.id]
  key_name               = "vockey"

  user_data = templatefile("${path.module}/init-script.sh", {
    file_content = "Kai Frasier Van"
  })
}

output "web_server_public_ip" {
  description = "Public IP address of the web server"
  value       = module.web_server.public_ip
}
