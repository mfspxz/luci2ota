MATCH (c:Capability {id: 'cap:sum-csv'})-[:HAS_CANDIDATE]->(a:Artifact)-[:PRODUCED_EVIDENCE]->(e:Evidence)
RETURN a.id AS candidate, a.revision AS revision, e.binding AS binding, e.expected_type AS expected_type, e.pinned_revision AS pinned_revision ORDER BY candidate;
