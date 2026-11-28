CREATE TABLE IF NOT EXISTS enhed_status (
    enhed      TEXT PRIMARY KEY,
    board      TEXT NOT NULL,
    sidst_set  TIMESTAMPTZ NOT NULL
);
