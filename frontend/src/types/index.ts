// Severity levels
export type SeverityLevel = 'mild' | 'moderate' | 'severe' | 'unknown';

// Age groups
export type AgeGroup = 'infant' | 'child' | 'adolescent' | 'adult' | 'elderly' | 'unknown';

// Entity types
export type EntityType = 'ADE' | 'DRUG' | 'MODIFIER' | 'ANATOMY';

// Entity from NER
export interface Entity {
  text: string;
  label: EntityType;
  start: number;
  end: number;
  confidence: number;
}

// Modifier information
export interface ModifierInfo {
  intensity: string | null;
  duration: string | null;
  frequency: string | null;
}

// Analysis request
export interface AnalyzeRequest {
  text: string;
  patient_age?: number | null;
  include_explanation?: boolean;
}

// Analysis response
export interface AnalyzeResponse {
  original_text: string;
  entities: Entity[];
  severity: SeverityLevel;
  severity_confidence: number;
  age_group: AgeGroup;
  modifiers: ModifierInfo;
  summary: string;
  processing_time_ms: number;
}

// Statistics types
export interface SeverityStats {
  mild: number;
  moderate: number;
  severe: number;
  unknown: number;
}

export interface AgeGroupStats {
  infant: number;
  child: number;
  adolescent: number;
  adult: number;
  elderly: number;
  unknown: number;
}

export interface TopItem {
  name: string;
  count: number;
  percentage: number;
}

export interface StatisticsResponse {
  total_records: number;
  severity_distribution: SeverityStats;
  age_distribution: AgeGroupStats;
  top_ades: TopItem[];
  top_drugs: TopItem[];
  last_updated: string;
}