import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TF = ROOT / "infra" / "terraform"


def _read_all_tf() -> str:
    return "\n".join(path.read_text() for path in TF.glob("*.tf"))


def test_terraform_declares_required_resources():
    tf = _read_all_tf()
    for resource in (
        'resource "aws_s3_bucket"',
        'resource "aws_iam_role"',
        'resource "aws_redshift_serverless_namespace"',
        'resource "aws_redshift_serverless_workgroup"',
        'resource "aws_budgets_budget"',
    ):
        assert resource in tf
    assert "default_iam_role_arn" in tf
    assert "s3:GetObject" in tf


def test_redshift_is_opt_in():
    variables = (TF / "variables.tf").read_text()
    assert 'variable "create_redshift"' in variables
    block_start = variables.index('variable "create_redshift"')
    block = variables[block_start : block_start + 300]
    assert "default     = false" in block
    main = (TF / "main.tf").read_text()
    opt_in = r"\{.*?count\s*=\s*var\.create_redshift \? 1 : 0"
    for resource in ("namespace", "workgroup"):
        pattern = rf'resource "aws_redshift_serverless_{resource}" "this" ' + opt_in
        assert re.search(pattern, main, re.DOTALL)


def test_terraform_files_exist():
    for name in (
        "versions.tf",
        "providers.tf",
        "variables.tf",
        "main.tf",
        "outputs.tf",
    ):
        assert (TF / name).exists()


def test_teardown_script_contract():
    script_path = ROOT / "scripts" / "teardown.sh"
    script = script_path.read_text()
    assert script_path.stat().st_mode & 0o111
    assert "read -r -p" in script
    assert "delete-workgroup" in script
    assert "delete-namespace" in script
    assert "s3 rm" in script
    if shutil.which("bash"):
        subprocess.run(["bash", "-n", str(script_path)], check=True)
