import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import type { Question } from "../types";

export function CollectionPage({ mode }: { mode: "wrong" | "bookmarked" }) {
  const [questions, setQuestions] = useState<Question[] | null>(null);
  useEffect(() => { api.questions(new URLSearchParams({ status: mode })).then(setQuestions); }, [mode]);
  if (!questions) return <Loading />;
  const title = mode === "wrong" ? "错题清单" : "架构收藏";
  return <div className="stack-lg"><section className="page-heading"><span className="eyebrow">Review queue</span><h1>{title}</h1><p>{mode === "wrong" ? "每个错误都对应一个值得补齐的判断链。" : "集中保存需要反复确认的架构概念。"}</p></section>
    {questions.length ? <><section className="collection-summary"><strong>{questions.length}</strong><span>道题等待复习</span><Link className="button primary" to={`/practice?status=${mode}`}>开始复习</Link></section><div className="question-list">{questions.map((question, index) => <Link key={question.id} to={`/practice?status=${mode}&question=${encodeURIComponent(question.id)}`}><span>{String(index + 1).padStart(2, "0")}</span><div><small>{question.track_name} · {question.source_set}</small><p>{question.content}</p></div><strong>→</strong></Link>)}</div></> : <div className="empty-state"><span>✓</span><h2>这里还是空的</h2><p>完成练习后，系统会自动整理需要复盘的内容。</p><Link className="button primary" to="/question-bank">开始练习</Link></div>}
  </div>;
}

