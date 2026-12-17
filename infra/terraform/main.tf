data "aws_caller_identity" "current" {}

locals {
  bucket_name = "${var.project_name}-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket" "data" {
  bucket        = local.bucket_name
  force_destroy = false

  tags = {
    Project = var.project_name
  }
}

resource "aws_s3_bucket_public_access_block" "data" {
  bucket                  = aws_s3_bucket.data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "data" {
  bucket = aws_s3_bucket.data.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_iam_role" "redshift_s3_read" {
  name = "${var.project_name}-redshift-s3-read"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "redshift.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })

  tags = {
    Project = var.project_name
  }
}

resource "aws_iam_role_policy" "redshift_s3_read" {
  name = "${var.project_name}-redshift-s3-read"
  role = aws_iam_role.redshift_s3_read.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["s3:GetObject", "s3:ListBucket"]
        Resource = [
          aws_s3_bucket.data.arn,
          "${aws_s3_bucket.data.arn}/${var.s3_prefix}/*",
        ]
      }
    ]
  })
}

resource "aws_redshift_serverless_namespace" "this" {
  count                 = var.create_redshift ? 1 : 0
  namespace_name        = var.redshift_namespace_name
  admin_username        = "adminuser"
  manage_admin_password = true
  default_iam_role_arn  = aws_iam_role.redshift_s3_read.arn
  publicly_accessible   = false

  tags = {
    Project = var.project_name
  }
}

resource "aws_redshift_serverless_workgroup" "this" {
  count               = var.create_redshift ? 1 : 0
  workgroup_name      = var.redshift_workgroup_name
  namespace_name      = aws_redshift_serverless_namespace.this[0].namespace_name
  base_capacity       = var.base_capacity
  publicly_accessible = false

  tags = {
    Project = var.project_name
  }
}

resource "aws_budgets_budget" "monthly" {
  name         = "${var.project_name}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = var.alert_emails
  }
}
