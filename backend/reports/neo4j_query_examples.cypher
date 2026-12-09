// Read-only examples. In Aura Query, run each :param command, then its query separately.

// DSLD ingredients
:param node_id => "snapshot:0004ed96288ba7d1e6f66f81afbb6b42cb79e448f9afb2f0707cb77ba9fa722c"
MATCH (a:ProductLabel {id: $node_id})-[r:DECLARES_OCCURRENCE]->(b:IngredientOccurrence) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// DSLD servings
:param node_id => "snapshot:0004ed96288ba7d1e6f66f81afbb6b42cb79e448f9afb2f0707cb77ba9fa722c"
MATCH (a:ProductLabel {id: $node_id})-[r:DECLARES_SERVING]->(b:Serving) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// DSLD label statements
:param node_id => "snapshot:0004ed96288ba7d1e6f66f81afbb6b42cb79e448f9afb2f0707cb77ba9fa722c"
MATCH (a:ProductLabel {id: $node_id})-[r:HAS_ASSERTION]->(b:LabelAssertion) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// NatMed claims
:param node_id => "natmed:1dcdcb859542de37540c85e3"
MATCH (a:Monograph {id: $node_id})-[r:HAS_PENDING_CLAIM]->(b:ClinicalClaim) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// NatMed supporting excerpts
:param node_id => "claim:0008546782b7d059155b42c7a15629bafa6b5311d09a56ad8336ead82c210447"
MATCH (a:ClinicalClaim {id: $node_id})-[r:SUPPORTED_BY_EXCERPT]->(b:SourceExcerpt) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// NatMed passages
:param node_id => "natmed:0d296c0daa1cccb456da568c:s0:w0"
MATCH (a:SourcePassage {id: $node_id})-[r:PASSAGE_OF]->(b:Monograph) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// RxNorm mappings
:param node_id => "occurrence:016e3b539ae46c6ce060e745c3e2c081b24dc924a7d39ecd57f5c581ea2361ff"
:param source => "rxnorm"
MATCH (a:IngredientOccurrence {id: $node_id})-[r:DENOTES_CONCEPT]->(b:TerminologyConcept) WHERE b.source_source = $source RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// MeSH mappings
:param node_id => "occurrence:016e3b539ae46c6ce060e745c3e2c081b24dc924a7d39ecd57f5c581ea2361ff"
:param source => "mesh"
MATCH (a:IngredientOccurrence {id: $node_id})-[r:DENOTES_CONCEPT]->(b:TerminologyConcept) WHERE b.source_source = $source RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// PubChem exact material mappings
:param node_id => "occurrence:2418798b14ad51ed0ed10f5eb96e7de4fa955e2cda8a99ef45018a06eef2bc3e"
:param source => "pubchem"
MATCH (a:IngredientOccurrence {id: $node_id})-[r:EXACT_MATERIAL_MATCH]->(b:ChemicalCompound) WHERE b.source_source = $source RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// Reddit passage source
:param node_id => "reddit:t1_19rg1ztatzi8z:s0:w0"
MATCH (a:SourcePassage {id: $node_id})-[r:PASSAGE_OF]->(b:RedditComment) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// Reddit replies
:param node_id => "reddit:t1_19rg1ztatzi8z"
MATCH (a:RedditComment {id: $node_id})-[r:REPLY_TO]->(b) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// Reddit thread context
:param node_id => "reddit:t1_19rg1ztatzi8z"
MATCH (a:RedditComment {id: $node_id})-[r:IN_THREAD]->(b:RedditPost) RETURN a.id AS start_id, r.id AS edge_id, b.id AS end_id, r.confidence AS confidence, r.evidence_ids AS evidence_ids, b.properties_json AS target_json ORDER BY edge_id;

// Missing ID returns no rows
:param node_id => "__supplementrx_deliberately_missing_query_test__"
MATCH (n:SupplementRxEntity {id: $node_id}) RETURN n.id AS id;
