// TRACE: M0-FN-01 / M0-FN-04 / M0-FN-05 -> docs/modules/M0-kernel-studio/functional.md

export interface ModuleDescriptor {
  module_id: string;
  title: string;
  short_summary: string;
  depends_on_modules: string[];
  upstream_envelopes: string[];
  produced_envelope: string;
  subscribed_events: string[];
  emitted_events: string[];
  doc_path: string;
  demo_ids: string[];
  mounted: boolean;
  order: number;
}

export interface HandoffEdge {
  edge_id: string;
  from_module: string;
  to_module: string;
  carrier: string;
  channel_type: string;
  precondition: string;
  summary: string;
}

export interface TopologySnapshot {
  baseline_version: string;
  module_count: number;
  mounted_count: number;
  ports: Record<string, boolean>;
  modules: ModuleDescriptor[];
  edges: HandoffEdge[];
}

export interface DemoCatalogItem {
  scenario_id: string;
  title: string;
  summary: string;
}

export interface WorkflowStepTrace {
  seq: number;
  title: string;
  status: "PASS" | "WARN" | "BLOCKED" | "INFO";
  detail: string;
  duration_ms: number;
}

export interface HandoffEventRecord {
  event_id: string;
  event_type: string;
  producer_module: string;
  subject_id: string;
  target_modules: string[];
  dispatch_status: string;
  detail: string;
  created_at: string;
}

export interface DemoRunResult {
  module_id: string;
  scenario_id: string;
  title: string;
  upstream_inputs: Array<{ label: string; detail: string }>;
  steps: WorkflowStepTrace[];
  output_envelope: Record<string, unknown> | null;
  emitted_events: HandoffEventRecord[];
}

export interface HealthInfo {
  status: string;
  baseline_version: string;
  db: {
    db_path: string;
    journal_mode: string;
    foreign_keys: boolean;
    tables: string[];
    table_count: number;
  };
  ports: Record<string, boolean>;
  llm_configured: boolean;
  llm_model: string;
  recent_events_count: number;
}

export interface SubjectHandoffs {
  subject_id: string;
  envelopes: Array<{
    envelope_type: string;
    subject_id: string;
    version: number;
    status_tag: string;
    produced_by: string;
    created_at: string;
    payload: Record<string, unknown>;
  }>;
  events: HandoffEventRecord[];
}
