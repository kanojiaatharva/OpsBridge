export type JsonRecord = Record<string, unknown>;

export type Evidence = {
  evidence_id: string;
  source_type?: string;
  source_id?: string;
  excerpt?: string;
  metadata?: JsonRecord;
};

export type ExceptionRecord = {
  exception_id: string;
  exception_type?: string;
  type?: string;
  rule_id?: string;
  severity: string;
  status: string;
  summary: string;
  entity_refs?: string[] | JsonRecord;
  evidence_ids?: string[];
  evidence?: Evidence[];
  calculation?: JsonRecord;
  created_at?: string;
  updated_at?: string;
};

export type Finding = {
  finding_id?: string;
  claim: string;
  finding_type?: string;
  confidence?: string;
  evidence_ids?: string[];
  calculations?: JsonRecord;
  calculation?: JsonRecord;
  interpretation?: string;
};

export type Investigation = {
  investigation_id: string;
  status: string;
  summary: string;
  findings: Finding[];
  evidence?: Evidence[];
  recommended_actions?: Array<string | { action_type?: string; reason?: string; description?: string }>;
  limitations?: string[];
  agent_mode?: string;
  provider?: string;
};

export type ActionRecord = {
  action_id: string;
  action_type: string;
  status: string;
  target_ref?: string;
  payload: JsonRecord;
  created_by?: string;
  approved_by?: string;
  created_at?: string;
  decided_at?: string;
  executed_at?: string;
  execution_result?: JsonRecord;
};

export type AuditRecord = {
  audit_id: number | string;
  actor_id: string;
  event_type: string;
  entity_type: string;
  entity_id: string;
  previous_state?: string;
  new_state?: string;
  details?: JsonRecord;
  created_at: string;
};
