MATCH (n)-[:PART_OF]->(p:Project) WHERE n.status IS NOT NULL
RETURN labels(n) AS label, n.status AS status, p.id AS project, count(n) AS n
ORDER BY label, status, project LIMIT 40;
