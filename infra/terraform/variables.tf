variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "aws_profile" {
  description = "Optional AWS CLI profile"
  type        = string
  default     = null
}

variable "project_name" {
  description = "Prefix used to name resources"
  type        = string
  default     = "parking-mvp"
}

variable "s3_prefix" {
  description = "Prefix inside the data bucket"
  type        = string
  default     = "parking-mvp"
}

variable "create_redshift" {
  description = "Create Redshift Serverless namespace and workgroup (incurs cost when on)"
  type        = bool
  default     = false
}

variable "redshift_namespace_name" {
  description = "Redshift Serverless namespace name"
  type        = string
  default     = "parking-mvp-ns"
}

variable "redshift_workgroup_name" {
  description = "Redshift Serverless workgroup name"
  type        = string
  default     = "parking-mvp-wg"
}

variable "base_capacity" {
  description = "Redshift Serverless base capacity in RPUs"
  type        = number
  default     = 8
}

variable "monthly_budget_usd" {
  description = "Monthly AWS Budgets limit in USD"
  type        = number
  default     = 20
}

variable "alert_emails" {
  description = "Email addresses for budget alerts"
  type        = list(string)
  default     = ["julio@example.com"]
}
