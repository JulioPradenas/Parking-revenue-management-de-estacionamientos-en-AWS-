CREATE SCHEMA IF NOT EXISTS bronze_parking;

CREATE TABLE IF NOT EXISTS bronze_parking.seattle_occupancy_raw (
    occupancydatetime VARCHAR(64),
    sourceelementkey VARCHAR(64),
    paidoccupancy VARCHAR(32),
    parkingspacecount VARCHAR(32),
    paidparkingarea VARCHAR(128),
    blockfacename VARCHAR(256),
    sideofstreet VARCHAR(16)
);

CREATE TABLE IF NOT EXISTS bronze_parking.seattle_blockfaces_raw (
    blockface_id VARCHAR(64),
    zone_id VARCHAR(128),
    blockface_name VARCHAR(256),
    side_of_street VARCHAR(16)
);

CREATE TABLE IF NOT EXISTS bronze_parking.sf_transactions_raw (
    post_id VARCHAR(64),
    session_start_dt VARCHAR(64),
    session_end_dt VARCHAR(64),
    gross_paid_amt VARCHAR(32),
    meter_event_type VARCHAR(16)
);

CREATE TABLE IF NOT EXISTS bronze_parking.sf_meters_raw (
    post_id VARCHAR(64),
    zone_id VARCHAR(128),
    street_name VARCHAR(128),
    street_num VARCHAR(32),
    active_meter_flag VARCHAR(16)
);
