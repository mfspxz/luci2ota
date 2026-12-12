MATCH (n) WHERE n.status = 'DISPROVEN' RETURN labels(n) AS kind, count(n) AS n ORDER BY kind;
