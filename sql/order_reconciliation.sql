-- One output row per order, using only accepted distinct payment events.
SELECT order_id,
       COUNT(*) AS posted_events,
       SUM(amount_cents) AS order_net_cents
FROM posted
GROUP BY order_id
ORDER BY order_id;
