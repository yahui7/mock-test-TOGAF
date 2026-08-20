import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import type { ExamResult } from "../types";

export function ExamResultPage() {
  const { attemptId = "" } = useParams();
  const [result, setResult] = useState<ExamResult | null>(null);
  useEffect(() => { api.examResult(attemptId).then(setResult); }, [attemptId]);
  if (!result) return <Loading />;
  if (result.percentage === null) return <div className="stack-lg"><section className="result-hero passed"><span className="eyebrow">Scenario practice complete</span><div className="score-ring"><strong>{result.completed_count}<small>/{result.question_count}</small></strong></div><h1>开放式情景测试已完成</h1><p>{result.title} · 已标记完成 {result.completed_count}/{result.question_count} 题 · 用时 {Math.floor(result.elapsed_seconds / 60)} 分钟</p><small>开放题不进行自动评分，请在逐题复盘中对照详细参考答案和评分重点自评。</small><div className="button-row center"><Link className="button primary" to={`/exam-attempts/${attemptId}/review`}>对照参考答案</Link><Link className="button secondary" to="/exams">返回试卷列表</Link></div></section></div>;
  return <div className="stack-lg"><section className={`result-hero ${result.recommended_passed ? "passed" : ""}`}><span className="eyebrow">Assessment complete</span><div className="score-ring"><strong>{result.percentage}<small>%</small></strong></div><h1>{result.recommended_passed ? "达到本地自测建议" : "还有一些判断链需要补齐"}</h1><p>{result.title} · 答对 {result.correct_count}/{result.question_count} 题 · 用时 {Math.floor(result.elapsed_seconds / 60)} 分钟</p><small>本套建议目标 {result.recommended_score}%，不代表官方合格标准。</small><div className="button-row center"><Link className="button primary" to={`/exam-attempts/${attemptId}/review`}>逐题复盘</Link><Link className="button secondary" to="/exams">返回试卷列表</Link></div></section></div>;
}
