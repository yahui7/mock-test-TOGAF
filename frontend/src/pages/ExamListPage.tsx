import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import type { ExamSet } from "../types";

export function ExamListPage() {
  const [exams, setExams] = useState<ExamSet[] | null>(null);
  const [starting, setStarting] = useState<string | null>(null);
  const navigate = useNavigate();
  useEffect(() => { api.examSets().then(setExams); }, []);
  async function start(id: string) { setStarting(id); try { const attempt = await api.createExam(id); navigate(`/exam-attempts/${attempt.id}`); } finally { setStarting(null); } }
  if (!exams) return <Loading />;
  return <div className="stack-lg"><section className="page-heading"><span className="eyebrow">Mock examinations</span><h1>在完整情境里检验判断</h1><p>Foundation 每套 40 题，Practitioner 每套 8 道场景题。用时和建议分数仅用于本地自测。</p></section>
    {(["foundation", "practitioner"] as const).map((track) => <section key={track}><div className="section-heading"><div><small>{track.toUpperCase()}</small><h2>{track === "foundation" ? "概念与方法" : "场景与治理决策"}</h2></div></div><div className="exam-grid">{exams.filter((exam) => exam.track_id === track).map((exam) => <article className="exam-card" key={exam.id}><div className="exam-card-top"><span>{exam.id.slice(-1)}</span><small>{exam.duration_minutes} MIN</small></div><h3>{exam.title}</h3><p>{exam.description}</p>{exam.scenario && <div className="scenario-preview">{exam.scenario}</div>}<div className="exam-meta"><span>{exam.question_count} 题</span><span>{exam.auto_scored ? `建议 ${exam.recommended_score}%` : "开放题自评"}</span><span>{exam.auto_scored ? exam.best_score === null ? "尚未作答" : `最佳 ${Math.round(exam.best_score / exam.question_count * 100)}%` : "详细参考答案"}</span></div><button className="button primary wide" disabled={starting === exam.id} onClick={() => start(exam.id)}>{starting === exam.id ? "正在创建试卷…" : "开始模拟考试"}</button></article>)}</div></section>)}
  </div>;
}
