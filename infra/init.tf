terraform {
  required_version = ">= 1.9"
  required_providers {
    aws     = { source = "hashicorp/aws", version = "~> 6.0" }
    archive = { source = "hashicorp/archive", version = "~> 2.7" }
  }
}
provider "aws" {
  region = "us-east-1"
  default_tags { tags = { Factory = "software-factory-ai" } }
}
data "aws_caller_identity" "me" {}
data "aws_vpc" "default" { default = true }
data "aws_subnets" "public" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
  filter {
    name   = "default-for-az"
    values = ["true"]
  }
  filter {
    name   = "map-public-ip-on-launch"
    values = ["true"]
  }
}
locals {
  account = data.aws_caller_identity.me.account_id
  prefix  = "arn:aws:ec2:us-east-1:${local.account}"
  managed = { StringEquals = { "aws:ResourceTag/Factory" = "software-factory-ai" } }
  subnet  = sort(data.aws_subnets.public.ids)[0]
}
resource "aws_security_group" "app" {
  name        = "sf-demo-web"
  description = "HTTP challenge and HTTPS only"
  vpc_id      = data.aws_vpc.default.id
  dynamic "ingress" {
    for_each = toset(["80", "443"])
    content {
      protocol    = "tcp"
      from_port   = tonumber(ingress.value)
      to_port     = tonumber(ingress.value)
      cidr_blocks = ["0.0.0.0/0"]
    }
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
resource "aws_ecr_repository" "apps" {
  name                 = "sf-demo"
  image_tag_mutability = "IMMUTABLE"
}
resource "aws_ecr_lifecycle_policy" "recent" {
  repository = aws_ecr_repository.apps.name
  policy     = jsonencode({ rules = [{ rulePriority = 1, description = "Keep recent builds", selection = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 6 }, action = { type = "expire" } }] })
}
resource "aws_iam_openid_connect_provider" "gh" {
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}
resource "aws_iam_role" "host" {
  name               = "sf-demo-host"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "ec2.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.host.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}
resource "aws_iam_instance_profile" "host" {
  name = "sf-demo-host"
  role = aws_iam_role.host.name
}
resource "aws_iam_role_policy" "pull" {
  role = aws_iam_role.host.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
    { Effect = "Allow", Action = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"], Resource = aws_ecr_repository.apps.arn }
  ] })
}
output "INSTANCE_PROFILE" { value = aws_iam_instance_profile.host.name }
output "SECURITY_GROUP" { value = aws_security_group.app.id }
output "SUBNET_ID" { value = local.subnet }
output "ECR_URL" { value = aws_ecr_repository.apps.repository_url }
