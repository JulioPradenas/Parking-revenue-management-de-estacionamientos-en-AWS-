import pytest

from parking_mvp.config import load_settings


def test_defaults():
    settings = load_settings(environ={})
    assert settings.seattle_days == 90
    assert settings.seattle_blockfaces == 40
    assert settings.sf_months == 6
    assert settings.sf_meters == 150
    assert settings.random_seed == 42
    assert settings.aws_region == "us-east-1"
    assert settings.s3_prefix == "parking-mvp"
    assert settings.redshift_database == "parking"
    assert settings.bigquery_project is None
    assert settings.bigquery_location == "US"


def test_rejects_out_of_range():
    with pytest.raises(ValueError):
        load_settings(environ={"SEATTLE_DAYS": "0"})
    with pytest.raises(ValueError):
        load_settings(environ={"SEATTLE_BLOCKFACES": "9"})
    with pytest.raises(ValueError):
        load_settings(environ={"SF_MONTHS": "1"})
    with pytest.raises(ValueError):
        load_settings(environ={"SF_METERS": "301"})


def test_bucket_is_optional():
    settings = load_settings(environ={"S3_BUCKET": "", "AWS_PROFILE": " "})
    assert settings.s3_bucket is None
    assert settings.aws_profile is None
    assert settings.redshift_workgroup is None


def test_reads_dotenv_when_environment_not_given(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text(
        "# comment\nBIGQUERY_PROJECT=parking-test\nSEATTLE_DAYS=30\nBIGQUERY_LOCATION=US\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("BIGQUERY_PROJECT", raising=False)
    monkeypatch.delenv("SEATTLE_DAYS", raising=False)
    settings = load_settings()
    assert settings.bigquery_project == "parking-test"
    assert settings.seattle_days == 30


def test_reads_env_values():
    settings = load_settings(
        environ={
            "AWS_REGION": "us-west-2",
            "AWS_PROFILE": "personal",
            "S3_BUCKET": "my-bucket",
            "S3_PREFIX": "dev",
            "REDSHIFT_WORKGROUP": "wg",
            "REDSHIFT_DATABASE": "analytics",
            "SEATTLE_DAYS": "30",
            "SEATTLE_BLOCKFACES": "10",
            "SF_MONTHS": "2",
            "SF_METERS": "20",
            "RANDOM_SEED": "7",
        }
    )
    assert settings.aws_region == "us-west-2"
    assert settings.aws_profile == "personal"
    assert settings.s3_bucket == "my-bucket"
    assert settings.s3_prefix == "dev"
    assert settings.redshift_workgroup == "wg"
    assert settings.redshift_database == "analytics"
    assert settings.seattle_days == 30
    assert settings.seattle_blockfaces == 10
    assert settings.sf_months == 2
    assert settings.sf_meters == 20
    assert settings.random_seed == 7
