data "archive_file" "guard" {
  type        = "zip"
  source_file = "${path.module}/watchdog.py"
  output_path = "${path.module}/stop.zip"
}
resource "aws_iam_role" "guard" {
  name               = "sf-demo-hour"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_cloudwatch_log_group" "guard" {
  name              = "/aws/lambda/sf-demo-hour"
  retention_in_days = 3
}
resource "aws_iam_role_policy" "guard" {
  role = aws_iam_role.guard.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "ec2:DescribeInstances", Resource = "*" },
    { Effect = "Allow", Action = "ec2:StopInstances", Resource = "${local.prefix}:instance/*", Condition = local.managed },
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.guard.arn}:*" }
  ] })
}
resource "aws_lambda_function" "guard" {
  filename         = data.archive_file.guard.output_path
  function_name    = "sf-demo-hour"
  role             = aws_iam_role.guard.arn
  handler          = "watchdog.handler"
  source_code_hash = data.archive_file.guard.output_base64sha256
  runtime          = "python3.13"
  timeout          = 20
  depends_on       = [aws_iam_role_policy.guard]
}
resource "aws_cloudwatch_event_rule" "minute" {
  name                = "sf-demo-minute"
  schedule_expression = "rate(1 minute)"
}
resource "aws_lambda_permission" "events" {
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.guard.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.minute.arn
}
resource "aws_cloudwatch_event_target" "guard" {
  rule       = aws_cloudwatch_event_rule.minute.name
  target_id  = "hour"
  arn        = aws_lambda_function.guard.arn
  depends_on = [aws_lambda_permission.events]
}
output "WATCHDOG" { value = aws_cloudwatch_event_rule.minute.name }
resource "aws_budgets_budget" "demo" {
  name         = "sf-demo-5usd"
  budget_type  = "COST"
  limit_amount = "5"
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
  notification {
    comparison_operator       = "GREATER_THAN"
    threshold                 = 80
    threshold_type            = "PERCENTAGE"
    notification_type         = "ACTUAL"
    subscriber_sns_topic_arns = [aws_sns_topic.cost.arn]
  }
  depends_on = [aws_sns_topic_policy.cost]
}
resource "aws_sns_topic" "cost" { name = "sf-demo-cost" }
resource "aws_sns_topic_policy" "cost" {
  arn    = aws_sns_topic.cost.arn
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Sid = "AWSBudgetNotification", Effect = "Allow", Principal = { Service = "budgets.amazonaws.com" }, Action = "SNS:Publish", Resource = aws_sns_topic.cost.arn, Condition = { StringEquals = { "aws:SourceAccount" = local.account } } }] })
}
resource "aws_sns_topic_subscription" "log" {
  topic_arn  = aws_sns_topic.cost.arn
  protocol   = "lambda"
  endpoint   = aws_lambda_function.guard.arn
  depends_on = [aws_lambda_permission.cost]
}
resource "aws_lambda_permission" "cost" {
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.guard.function_name
  principal     = "sns.amazonaws.com"
  source_arn    = aws_sns_topic.cost.arn
}
