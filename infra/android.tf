data "archive_file" "directory" {
  type        = "zip"
  source_file = "${path.module}/discovery.py"
  output_path = "${path.module}/directory.zip"
}
resource "aws_iam_role" "directory" {
  name = "sf-android-directory"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole"
  }] })
}
resource "aws_iam_role_policy" "directory" {
  role = aws_iam_role.directory.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow", Action = "ec2:DescribeInstances", Resource = "*",
    Condition = { StringEquals = { "aws:RequestedRegion" = "us-east-1" } }
  }] })
}
resource "aws_lambda_function" "directory" {
  filename         = data.archive_file.directory.output_path
  function_name    = "sf-android-directory"
  role             = aws_iam_role.directory.arn
  handler          = "discovery.handler"
  source_code_hash = data.archive_file.directory.output_base64sha256
  runtime          = "python3.13"
  timeout          = 6
  depends_on       = [aws_iam_role_policy.directory]
}
resource "aws_apigatewayv2_api" "directory" {
  name          = "sf-android-directory"
  protocol_type = "HTTP"
}
resource "aws_apigatewayv2_integration" "directory" {
  api_id                 = aws_apigatewayv2_api.directory.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.directory.invoke_arn
  payload_format_version = "2.0"
  integration_method     = "POST"
}
resource "aws_apigatewayv2_route" "directory" {
  api_id    = aws_apigatewayv2_api.directory.id
  route_key = "GET /apps/{app}"
  target    = "integrations/${aws_apigatewayv2_integration.directory.id}"
}
resource "aws_lambda_permission" "directory" {
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.directory.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.directory.execution_arn}/*/GET/apps/*"
}
resource "aws_apigatewayv2_stage" "directory" {
  api_id      = aws_apigatewayv2_api.directory.id
  name        = "$default"
  auto_deploy = true
  default_route_settings {
    throttling_burst_limit = 10
    throttling_rate_limit  = 2
  }
}
output "DISCOVERY_URL" { value = aws_apigatewayv2_api.directory.api_endpoint }
