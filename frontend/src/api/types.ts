export type RunStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface Task {
  id: number
  name: string
  description: string | null
  model_list: string[]
  eval_criteria: { name: string; criteria: string; weight?: number }[]
  radar_axes: string[]
  created_at: string
  updated_at: string
}

export interface PromptVariant {
  id: number
  task_id: number
  name: string
  template_text: string
  version: number
  is_active: boolean
  created_at: string
}

export interface TestCase {
  id: number
  task_id: number
  input: string
  expected_output: string
  context: string | null
  retrieval_context: string[] | null
  extra_metadata: Record<string, string> | null
  created_at: string
}

export interface Scorecard {
  id: number
  run_id: number
  variant_id: number
  model: string
  accuracy: number | null
  brier_score: number | null
  token_cost_usd: number | null
  semantic_consistency: number | null
  avg_latency_ms: number | null
  deepeval_answer_relevancy: number | null
  deepeval_faithfulness: number | null
  deepeval_hallucination: number | null
  deepeval_g_eval: Record<string, number> | null
  ragas_faithfulness: number | null
  ragas_answer_relevancy: number | null
  ragas_context_precision: number | null
  ragas_context_recall: number | null
  sample_count: number
  computed_at: string
}

export interface RunResult {
  id: number
  run_id: number
  variant_id: number
  test_case_id: number
  model: string
  raw_output: string | null
  input_tokens: number
  output_tokens: number
  latency_ms: number
  scores: Record<string, number | null>
  error: string | null
}

export interface RunDetail {
  id: number
  task_id: number
  status: RunStatus
  triggered_at: string
  completed_at: string | null
  config_snapshot: Record<string, unknown>
  error_message: string | null
  scorecards: Scorecard[]
  results: RunResult[]
  regression_detected: boolean
  previous_run_id: number | null
  regression_affected: {
    variant_id: number
    model: string
    current: number
    previous: number
    delta: number
  }[]
}

export interface RunSummary {
  id: number
  task_id: number
  status: RunStatus
  triggered_at: string
  completed_at: string | null
  scorecards: Scorecard[]
}

export interface Suggestion {
  variant_id: number
  variant_name: string
  suggested_rewrite: string
  rationale: string
}
