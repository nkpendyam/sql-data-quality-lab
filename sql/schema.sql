CREATE TABLE posted (
    source_row INTEGER PRIMARY KEY,
    event_id TEXT NOT NULL UNIQUE,
    order_id TEXT NOT NULL,
    event_date TEXT NOT NULL,
    customer_id TEXT,
    event_type TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    CHECK ((event_type = 'sale' AND amount_cents > 0)
        OR (event_type = 'refund' AND amount_cents < 0))
) STRICT;

CREATE TABLE rejects (
    source_row INTEGER PRIMARY KEY,
    event_id TEXT NOT NULL,
    reason TEXT NOT NULL
) STRICT;
