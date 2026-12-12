MATCH (n) WHERE n.status IS NOT NULL RETURN n.status AS status, count(n) AS n ORDER BY status;
