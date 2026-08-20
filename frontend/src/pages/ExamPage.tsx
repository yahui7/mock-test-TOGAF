import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import { QuestionCard } from "../components/QuestionCard";
import type { ExamAttempt } from "../types";

function formatTime(seconds: number) {
  const minutes = Math.floor(seconds / 60).toString().padStart(2, "0");
  const rest = (seconds % 60).toString().padStart(2, "0");
  return `${minutes}:${rest}`;
}

export function ExamPage() {
  const { attemptId = "" } = useParams();
  const navigate = useNavigate();
  const [attempt, setAttempt] = useState<ExamAttempt | null>(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string[]>>({});
  const [marked, setMarked] = useState<Record<string, boolean>>({});
  const [elapsed, setElapsed] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => { api.examAttempt(attemptId).then((data) => {
    if (data.status === "submitted") { navigate(`/exam-attempts/${attemptId}/result`, { replace: true }); return; }
    setAttempt(data); setElapsed(data.elapsed_seconds);
    setAnswers(Object.fromEntries(data.questions.map((q) => [q.id, q.selected_options ?? []])));
    setMarked(Object.fromEntries(data.questions.map((q) => [q.id, Boolean(q.marked)])));
  }); }, [attemptId, navigate]);
  useEffect(() => { if (!attempt) return; const timer = window.setInterval(() => setElapsed((value) => value + 1), 1000); return () => window.clearInterval(timer); }, [attempt]);

  const answered = useMemo(() => Object.values(answers).filter((value) => value.length).length, [answers]);
  const remaining = attempt ? Math.max(attempt.duration_minutes * 60 - elapsed, 0) : 0;

  async function finish(auto = false) {
    if (!attempt || submitting) return;
    const unanswered = attempt.questions.length - answered;
    if (!auto && !window.confirm(unanswered ? `还有 ${unanswered} 题未作答，确定交卷吗？` : "所有题目已完成，确定交卷吗？")) return;
    setSubmitting(true);
    try { await api.submitExam(attemptId, elapsed); navigate(`/exam-attempts/${attemptId}/result`); }
    catch { setSubmitting(false); }
  }
  useEffect(() => { if (attempt && remaining === 0 && !submitting) void finish(true); }, [remaining, attempt]);

  if (!attempt) return <Loading text="正在装载试卷…" />;
  const question = attempt.questions[index]!;
  async function updateAnswer(next: string[]) { setAnswers((current) => ({ ...current, [question.id]: next })); await api.saveExamAnswer(attemptId, question.id, next, Boolean(marked[question.id]), elapsed); }
  async function toggleMark() { const next = !marked[question.id]; setMarked((current) => ({ ...current, [question.id]: next })); await api.saveExamAnswer(attemptId, question.id, answers[question.id] ?? [], next, elapsed); }
  async function toggleEssayDone() { const next = answers[question.id]?.includes("DONE") ? [] : ["DONE"]; await updateAnswer(next); }

  return <div className="exam-page"><header className="exam-toolbar"><div><small>IN PROGRESS</small><strong>{attempt.title}</strong><span>已答 {answered}/{attempt.questions.length}</span></div><div className={`exam-time ${remaining < 300 ? "urgent" : ""}`}><small>剩余时间</small><strong>{formatTime(remaining)}</strong></div><button className="button danger" disabled={submitting} onClick={() => finish(false)}>{submitting ? "交卷中…" : "交卷"}</button></header>
    {attempt.scenario && <details className="exam-scenario" open><summary>本套场景</summary><p>{attempt.scenario}</p></details>}
    <div className="exam-content"><section className="exam-question-area"><div className="question-actions"><span>QUESTION {String(index + 1).padStart(2, "0")}</span><button className={`icon-button ${marked[question.id] ? "active" : ""}`} onClick={toggleMark}>{marked[question.id] ? "★ 已标记" : "☆ 标记"}</button></div><QuestionCard question={question} selected={answers[question.id] ?? []} onChange={updateAnswer} showScenario={false}/>{question.type === "essay" && <button className={`button wide ${answers[question.id]?.includes("DONE") ? "secondary" : "primary"}`} onClick={toggleEssayDone}>{answers[question.id]?.includes("DONE") ? "✓ 已完成本题（点击撤销）" : "标记本题已完成"}</button>}<div className="exam-controls"><button className="button secondary" disabled={index === 0} onClick={() => setIndex(index - 1)}>← 上一题</button><button className="button primary" disabled={index === attempt.questions.length - 1} onClick={() => setIndex(index + 1)}>下一题 →</button></div></section>
      <aside className="answer-sheet"><div><small>NAVIGATION</small><h3>答题卡</h3><p><i className="dot answered"/> 已答　<i className="dot"/> 未答</p></div><div className="answer-grid">{attempt.questions.map((item, itemIndex) => <button key={item.id} className={`${answers[item.id]?.length ? "answered" : ""} ${itemIndex === index ? "current" : ""}`} onClick={() => setIndex(itemIndex)}>{itemIndex + 1}{marked[item.id] && <sup>★</sup>}</button>)}</div></aside>
    </div>
  </div>;
}
