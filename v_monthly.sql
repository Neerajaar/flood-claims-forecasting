-- Monthly claim counts and payments; excludes recent, possibly incomplete months
CREATE OR REPLACE VIEW v_monthly AS
WITH months AS (
  SELECT generate_series(DATE '2000-01-01',
           date_trunc('month', CURRENT_DATE) - INTERVAL '7 months',
           INTERVAL '1 month')::date AS month
),
claims AS (
  SELECT date_trunc('month', dateofloss)::date AS month,
         COUNT(*) AS claim_count,
         SUM(COALESCE(amountpaidonbuildingclaim, 0)) AS building_paid,
         SUM(COALESCE(amountpaidoncontentsclaim, 0)) AS contents_paid,
         COUNT(*) FILTER (WHERE COALESCE(amountpaidonbuildingclaim, 0)
           + COALESCE(amountpaidoncontentsclaim, 0) > 0) AS paid_claims
  FROM raw_claims
  GROUP BY 1
)
SELECT m.month,
       COALESCE(c.claim_count, 0) AS claim_count,
       COALESCE(c.building_paid, 0) + COALESCE(c.contents_paid, 0) AS paid_amount,
       COALESCE(c.building_paid, 0) AS building_paid,
       COALESCE(c.contents_paid, 0) AS contents_paid,
       COALESCE(c.paid_claims, 0) AS paid_claims
FROM months m
LEFT JOIN claims c USING (month);
