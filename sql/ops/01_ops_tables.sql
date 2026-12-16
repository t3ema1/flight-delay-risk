-- ops: pipeline configuration, run log and data-quality results. Safe to re-run.
USE FlightRisk;
GO

IF OBJECT_ID(N'ops.config') IS NULL
CREATE TABLE ops.config (
    config_key   varchar(50)  NOT NULL PRIMARY KEY,
    config_value varchar(100) NOT NULL,
    description  nvarchar(200) NULL
);
GO
-- Business assumptions (docs/project_brief.md, "Key definitions"). Changing claim_delay_minutes requires
-- re-running core.usp_refresh_claim_flag (or reloading).
MERGE ops.config AS t
USING (VALUES
    ('claim_delay_minutes', '180',  N'Arrival delay (min) at or above which a policy pays out'),
    ('on_time_minutes',     '15',   N'Arrival delay (min) below which a flight is on time (DOT definition)')
) AS s(config_key, config_value, description)
ON t.config_key = s.config_key
WHEN NOT MATCHED THEN INSERT (config_key, config_value, description) VALUES (s.config_key, s.config_value, s.description);
GO

IF OBJECT_ID(N'ops.load_log') IS NULL
CREATE TABLE ops.load_log (
    run_id        int IDENTITY(1,1) PRIMARY KEY,
    load_month    char(7)       NOT NULL,          -- 'YYYY-MM'
    source_file   varchar(260)  NULL,
    rows_in_file  int           NULL,
    rows_loaded   int           NULL,
    status        varchar(20)   NOT NULL,          -- running / succeeded / failed
    message       nvarchar(2000) NULL,
    started_at    datetime2(0)  NOT NULL DEFAULT SYSDATETIME(),
    finished_at   datetime2(0)  NULL
);
GO

IF OBJECT_ID(N'ops.dq_results') IS NULL
CREATE TABLE ops.dq_results (
    run_id       int          NOT NULL,
    load_month   char(7)      NOT NULL,
    test_name    varchar(100) NOT NULL,
    severity     varchar(10)  NOT NULL,            -- error (blocks the load) / warn
    failed_rows  bigint       NOT NULL,
    passed       bit          NOT NULL,
    details      nvarchar(500) NULL,
    checked_at   datetime2(0) NOT NULL DEFAULT SYSDATETIME()
);
GO
