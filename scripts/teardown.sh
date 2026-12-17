#!/usr/bin/env bash
set -euo pipefail

REGION="${AWS_REGION:-us-east-1}"
BUCKET="${S3_BUCKET:-}"
WORKGROUP="${REDSHIFT_WORKGROUP:-}"
NAMESPACE="${REDSHIFT_NAMESPACE:-}"

if [[ -z "$BUCKET" && -z "$WORKGROUP" && -z "$NAMESPACE" ]]; then
  echo "Nothing to tear down: set S3_BUCKET, REDSHIFT_WORKGROUP and/or REDSHIFT_NAMESPACE."
  exit 1
fi

echo "Teardown plan (region: ${REGION}):"
[[ -n "$WORKGROUP" ]] && echo "  - delete Redshift Serverless workgroup: ${WORKGROUP}"
[[ -n "$NAMESPACE" ]] && echo "  - delete Redshift Serverless namespace: ${NAMESPACE}"
[[ -n "$BUCKET" ]] && echo "  - empty S3 bucket: ${BUCKET}"

read -r -p "Type 'yes' to continue: " CONFIRM
if [[ "$CONFIRM" != "yes" ]]; then
  echo "Aborted."
  exit 0
fi

if [[ -n "$WORKGROUP" ]]; then
  aws redshift-serverless delete-workgroup \
    --workgroup-name "$WORKGROUP" \
    --region "$REGION" >/dev/null
  echo "Delete requested for workgroup ${WORKGROUP}."
fi

if [[ -n "$NAMESPACE" ]]; then
  aws redshift-serverless delete-namespace \
    --namespace-name "$NAMESPACE" \
    --region "$REGION" >/dev/null
  echo "Delete requested for namespace ${NAMESPACE}."
fi

if [[ -n "$BUCKET" ]]; then
  aws s3 rm "s3://${BUCKET}" --recursive --region "$REGION" >/dev/null
  echo "Bucket ${BUCKET} emptied. Remove it manually only if no longer needed."
fi
