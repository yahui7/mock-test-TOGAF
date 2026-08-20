import type { ExamAttempt, ExamResult, ExamSet, Overview, Question, Track } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "请求失败" }));
    throw new Error(payload.detail ?? "请求失败");
  }
  return response.json() as Promise<T>;
}

export const api = {
  overview: () => request<Overview>("/api/statistics/overview"),
  tracks: () => request<Track[]>("/api/tracks"),
  questions: (params: URLSearchParams) => request<Question[]>(`/api/questions?${params}`),
  submitPractice: (questionId: string, selectedOptions: string[]) =>
    request<{ correct: boolean | null; correct_options: string[]; explanation: string }>("/api/practice/answer", {
      method: "POST",
      body: JSON.stringify({ question_id: questionId, selected_options: selectedOptions })
    }),
  setMastery: (questionId: string, mastery: string) =>
    request<{ question_id: string; mastery: string; bookmarked: boolean; auto_bookmarked: boolean }>(`/api/questions/${questionId}/progress`, {
      method: "PATCH",
      body: JSON.stringify({ mastery })
    }),
  setBookmark: (questionId: string, bookmarked: boolean) =>
    request(`/api/questions/${questionId}/bookmark`, {
      method: "PUT",
      body: JSON.stringify({ bookmarked })
    }),
  examSets: () => request<ExamSet[]>("/api/exam-sets"),
  createExam: (examSetId: string) => request<{ id: string }>("/api/exam-attempts", {
    method: "POST",
    body: JSON.stringify({ exam_set_id: examSetId })
  }),
  examAttempt: (attemptId: string) => request<ExamAttempt>(`/api/exam-attempts/${attemptId}`),
  saveExamAnswer: (attemptId: string, questionId: string, selectedOptions: string[], marked: boolean, elapsedSeconds: number) =>
    request(`/api/exam-attempts/${attemptId}/answers/${questionId}`, {
      method: "PUT",
      body: JSON.stringify({ selected_options: selectedOptions, marked, elapsed_seconds: elapsedSeconds })
    }),
  submitExam: (attemptId: string, elapsedSeconds: number) => request<ExamResult>(`/api/exam-attempts/${attemptId}/submit`, {
    method: "POST",
    body: JSON.stringify({ elapsed_seconds: elapsedSeconds })
  }),
  examResult: (attemptId: string) => request<ExamResult>(`/api/exam-attempts/${attemptId}/result`),
  examReview: (attemptId: string) => request<{ id: string; title: string; scenario: string | null; questions: Question[] }>(`/api/exam-attempts/${attemptId}/review`)
};
