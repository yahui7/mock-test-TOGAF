export interface Option { key: string; content: string; }

export interface Progress {
  attempts: number;
  correct_count: number;
  wrong_count: number;
  mastery: "unknown" | "weak" | "uncertain" | "mastered";
}

export interface Question {
  id: string;
  type: "single" | "essay";
  track_id: "foundation" | "practitioner";
  track_name: string;
  source_set: string;
  number: number;
  content: string;
  scenario: string | null;
  options: Option[];
  progress: Progress;
  bookmarked: boolean;
  position?: number;
  selected_options?: string[];
  marked?: boolean;
  answer?: string[];
  explanation?: string;
  is_correct?: boolean;
}

export interface Track {
  id: "foundation" | "practitioner";
  name: string;
  description: string;
  recommended_score: number;
  question_count: number;
  attempted_count: number;
  accuracy: number;
}

export interface Overview {
  total_questions: number;
  attempted_questions: number;
  total_attempts: number;
  correct_attempts: number;
  accuracy: number;
  wrong_questions: number;
  bookmarks: number;
  exams_completed: number;
}

export interface ExamSet {
  id: string;
  track_id: string;
  title: string;
  description: string;
  scenario: string | null;
  duration_minutes: number;
  recommended_score: number;
  question_count: number;
  auto_scored: boolean;
  best_score: number | null;
}

export interface ExamAttempt {
  id: string;
  exam_set_id: string;
  title: string;
  status: string;
  scenario: string | null;
  duration_minutes: number;
  elapsed_seconds: number;
  questions: Question[];
}

export interface ExamResult {
  id: string;
  title: string;
  status: string;
  score: number;
  total_score: number;
  correct_count: number;
  question_count: number;
  evaluated_count: number;
  completed_count: number;
  percentage: number | null;
  recommended_score: number;
  recommended_passed: boolean | null;
  elapsed_seconds: number;
}
