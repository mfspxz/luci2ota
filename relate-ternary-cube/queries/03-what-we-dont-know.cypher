MATCH (n) WHERE n.status = 'UNKNOWN' RETURN labels(n) AS kind, n.name AS unknown ORDER BY kind, unknown LIMIT 20;
