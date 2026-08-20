import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import { QuestionCard } from "../components/QuestionCard";
import type { Question } from "../types";

export function ExamReviewPage() {
  const { attemptId = "" } = useParams();
  const [data, setData] = useState<{ title: string; scenario: string | null; questions: Question[] } | null>(null);
  const [wrongOnly, setWrongOnly] = useState(true);
  useEffect(() => { api.examReview(attemptId).then(setData); }, [attemptId]);
  if (!data) return <Loading />;
  const subjective = data.questions.every((question) => question.type === "essay");
  const questions = !subjective && wrongOnly ? data.questions.filter((question) => !question.is_correct) : data.questions;
  return <div className="stack-lg"><section className="page-heading"><span className="eyebrow">Exam review</span><h1>{data.title}</h1><p>沿着“题目所处阶段—关键关注点—治理边界”重新检查每一个判断。</p>{!subjective && <label className="toggle"><input type="checkbox" checked={wrongOnly} onChange={(event) => setWrongOnly(event.target.checked)}/><span/>只看错题</label>}</section>
    {data.scenario && <section className="scenario-box large"><strong>场景背景</strong><p>{data.scenario}</p></section>}
    {!questions.length ? <div className="empty-state"><span>✓</span><h2>本套没有错题</h2><p>很好，接下来可以切换另一套试卷检验稳定性。</p></div> : <div className="review-list">{questions.map((question) => <article className="review-item" key={question.id}><div className={`review-status ${question.type === "essay" ? "" : question.is_correct ? "success-text" : "danger-text"}`}>第 {question.position} 题 · {question.type === "essay" ? "开放题自评" : question.is_correct ? "正确" : "错误"}</div><QuestionCard question={question} selected={question.selected_options ?? []} onChange={() => {}} disabled correctOptions={question.answer} showScenario={false}/><section className="answer-panel">{question.type !== "essay" && <p>你的答案：{question.selected_options?.join("、") || "未作答"}　正确答案：{question.answer?.join("、")}</p>}<div className="explanation"><strong>{question.type === "essay" ? "详细参考答案与评分重点" : "判断依据"}</strong><p>{question.explanation}</p></div></section></article>)}</div>}
  </div>;
}
