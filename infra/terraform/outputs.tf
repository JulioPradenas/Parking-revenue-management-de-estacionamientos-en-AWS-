output "bucket_name" {
  description = "S3 bucket for raw and staged Parquet data"
  value       = aws_s3_bucket.data.bucket
}

output "redshift_role_arn" {
  description = "IAM role for Redshift COPY from S3"
  value       = aws_iam_role.redshift_s3_read.arn
}

output "redshift_workgroup_name" {
  description = "Redshift Serverless workgroup name when created"
  value       = var.create_redshift ? aws_redshift_serverless_workgroup.this[0].workgroup_name : null
}

output "redshift_namespace_name" {
  description = "Redshift Serverless namespace name when created"
  value       = var.create_redshift ? aws_redshift_serverless_namespace.this[0].namespace_name : null
}
