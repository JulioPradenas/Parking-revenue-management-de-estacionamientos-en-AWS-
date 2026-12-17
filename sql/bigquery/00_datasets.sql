-- BigQuery Sandbox datasets. The Python loader creates them automatically.
-- Replace YOUR_PROJECT with your sandbox project id if running manually.
CREATE SCHEMA IF NOT EXISTS `YOUR_PROJECT.bronze_parking`;
CREATE SCHEMA IF NOT EXISTS `YOUR_PROJECT.silver_parking`;
CREATE SCHEMA IF NOT EXISTS `YOUR_PROJECT.gold_parking`;
