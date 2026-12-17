SELECT COUNT(*) AS accepted,
       (SELECT COUNT(*) FROM rejects) AS rejected,
       COALESCE(SUM(CASE WHEN event_type = 'sale' THEN amount_cents END), 0) AS gross,
       COALESCE(SUM(CASE WHEN event_type = 'refund' THEN amount_cents END), 0) AS refunds,
       COALESCE(SUM(amount_cents), 0) AS net,
       COALESCE(SUM(CASE WHEN customer_id IS NOT NULL THEN amount_cents END), 0) AS known_net,
       COALESCE(SUM(CASE WHEN customer_id IS NULL THEN amount_cents END), 0) AS unknown_net
FROM posted;
