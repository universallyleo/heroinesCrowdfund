CREATE TABLE IF NOT EXISTS milestones (
    agency_id TEXT NOT NULL
        CHECK (length(agency_id) > 0 AND agency_id NOT GLOB '*[^a-z0-9_]*'),
    project_id TEXT NOT NULL
        CHECK (project_id GLOB '[1-9]*' AND project_id NOT GLOB '*[^0-9]*'),
    revision TEXT NOT NULL
        CHECK (length(revision) = 64 AND revision NOT GLOB '*[^0-9a-f]*'),
    position INTEGER NOT NULL
        CHECK (typeof(position) = 'integer' AND position >= 1),
    amount_thousand_yen NUMERIC NOT NULL
        CHECK (typeof(amount_thousand_yen) IN ('integer', 'real')
               AND amount_thousand_yen > 0
               AND amount_thousand_yen <= 9007199254740.991
               AND amount_thousand_yen = round(amount_thousand_yen, 3)),
    unlock TEXT NOT NULL
        CHECK (typeof(unlock) = 'text' AND length(trim(unlock)) > 0),
    PRIMARY KEY (agency_id, project_id, revision, position)
);
