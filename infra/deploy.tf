resource "aws_iam_role" "ci" {
  name = "sf-demo-actions"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Principal = { Federated = aws_iam_openid_connect_provider.gh.arn }, Action = "sts:AssumeRoleWithWebIdentity",
    Condition = { StringEquals = {
      "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com",
      "token.actions.githubusercontent.com:sub" = ["repo:Sebitafx@168140475/software-factory-ai@1498203867:ref:refs/heads/main", "repo:Sebitafx/software-factory-ai:ref:refs/heads/main"]
    } }
  }] })
}
resource "aws_iam_role_policy" "ci" {
  role = aws_iam_role.ci.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["ec2:DescribeInstances", "ec2:DescribeImages", "ec2:DescribeInstanceStatus", "ssm:DescribeInstanceInformation", "ssm:GetCommandInvocation", "ecr:GetAuthorizationToken"], Resource = "*", Condition = { StringEquals = { "aws:RequestedRegion" = "us-east-1" } } },
    { Effect = "Allow", Action = ["events:DescribeRule", "events:ListTargetsByRule"], Resource = aws_cloudwatch_event_rule.minute.arn },
    { Effect = "Allow", Action = ["ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage", "ecr:DescribeImages", "ecr:BatchCheckLayerAvailability", "ecr:CompleteLayerUpload", "ecr:InitiateLayerUpload", "ecr:PutImage", "ecr:UploadLayerPart"], Resource = aws_ecr_repository.apps.arn },
    { Effect = "Allow", Action = "iam:PassRole", Resource = aws_iam_role.host.arn, Condition = { StringEquals = { "iam:PassedToService" = "ec2.amazonaws.com" } } },
    { Effect = "Allow", Action = "ec2:RunInstances", Resource = ["arn:aws:ec2:us-east-1::image/*", "${local.prefix}:network-interface/*", "${local.prefix}:subnet/${local.subnet}", aws_security_group.app.arn] },
    { Effect = "Allow", Action = "ec2:RunInstances", Resource = "${local.prefix}:instance/*", Condition = { StringEquals = { "aws:RequestTag/Factory" = "software-factory-ai", "ec2:InstanceType" = "t3.micro", "ec2:MetadataHttpTokens" = "required" } } },
    { Effect = "Allow", Action = "ec2:RunInstances", Resource = "${local.prefix}:volume/*", Condition = { NumericLessThanEquals = { "ec2:VolumeSize" = 12 }, StringEquals = { "ec2:VolumeType" = "gp3", "aws:RequestTag/Factory" = "software-factory-ai" } } },
    { Effect = "Allow", Action = "ec2:CreateTags", Resource = ["${local.prefix}:instance/*", "${local.prefix}:volume/*"], Condition = { StringEquals = { "ec2:CreateAction" = "RunInstances" } } },
    { Effect = "Allow", Action = ["ec2:StartInstances", "ec2:StopInstances", "ec2:TerminateInstances", "ssm:SendCommand"], Resource = "${local.prefix}:instance/*", Condition = local.managed },
    { Effect = "Allow", Action = "ssm:SendCommand", Resource = "arn:aws:ssm:us-east-1::document/AWS-RunShellScript" }
  ] })
}
output "AWS_ROLE_ARN" { value = aws_iam_role.ci.arn }
