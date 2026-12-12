// glasslight-v1 SYNTHETIC seam (GPT Slack 2026-12-11, verified locally as data contract; not canonical, not authorization)
MATCH (l:Layer)-[:HAS_CLAIM]->(c:Claim)-[:LOCATED_AT]->(p:Place)-[:IN_REGION]->(r:Region)
WHERE l.id IN $allowed AND c.event_day <= $cutoff
  AND ($claim = '' OR c.id = $claim)
  AND ($place = '' OR p.id = $place)
  AND ($region = '' OR r.id = $region)
OPTIONAL MATCH (e:Evidence)-[:BEARS_ON]->(c) WHERE e.known_day <= $cutoff
OPTIONAL MATCH (e)-[:FROM_SOURCE]->(s:Source)
RETURN l.id AS strata_id,c.id AS claim_id,p.id AS place_id,r.id AS region_id,e.id AS evidence_id,s.root AS source_root,e.polarity AS polarity,e.strength AS strength,e.known_day AS known_day
ORDER BY claim_id,known_day,evidence_id
