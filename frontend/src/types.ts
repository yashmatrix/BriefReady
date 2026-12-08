export type ProjectType = 'auto' | 'website' | 'app' | 'design' | 'content';
export type Status = 'Confirmed' | 'Unclear' | 'Missing';
export type Polarity = 'required' | 'excluded' | 'undecided';
export type ItemKind = 'deliverable' | 'feature' | 'number' | 'vague' | 'decision' | 'missing' | 'constraint';

export interface ReviewFlag {
  type: 'negation' | 'condition' | 'conflict' | 'tension' | 'fuzzy' | 'ai_review';
  message: string;
}

export interface ClientQuestion {
  key: string;
  text: string;
  why: string;
  suggested_default: string;
  priority: number;
}

export interface EvidenceItem {
  id: string;
  key: string | null;
  label: string;
  kind: ItemKind;
  status: Status;
  polarity: Polarity;
  quote: string | null;
  start: number | null;
  end: number | null;
  source: string;
  reason: string;
  flags: ReviewFlag[];
  questions: ClientQuestion[];
  suggested_reading: Polarity | null;
  group_id: string | null;
  condition: string | null;
  edited: boolean;
  team_note: string | null;
}

export interface ClarityScore {
  confirmed: number;
  total: number;
  vague_terms: number;
  conflicts: number;
  flagged: number;
  undecided: number;
  risk: 'Low' | 'Medium' | 'High';
}

export interface AnalyzeResponse {
  original_text: string;
  project_type: Exclude<ProjectType, 'auto'>;
  items: EvidenceItem[];
  questions: ClientQuestion[];
  score: ClarityScore;
  quote_gate: string;
  engine: string;
  ai_used: boolean;
  notice: string | null;
}

export interface ReplyChange {
  item_id: string;
  label: string;
  before: string;
  after: string;
  previous_value: string | null;
  new_value: string | null;
}

export interface ReplyResponse {
  items: EvidenceItem[];
  questions: ClientQuestion[];
  before_score: ClarityScore;
  after_score: ClarityScore;
  changes: ReplyChange[];
  matched_count: number;
  message: string;
}
