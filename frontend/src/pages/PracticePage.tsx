import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import { QuestionCard } from "../components/QuestionCard";
import type { Question } from "../types";

type AnswerResult = { correct: boolean | null; correct_options: string[]; explanation: string };

export function PracticePage() {
  const [searchParams] = useSearchParams();
  const [questions, setQuestions] = useState<Question[] | null>(null);
  const [index, setIndex] = useState(0);
  const [selected, setSelected] = useState<string[]>([]);
  const [result, setResult] = useState<AnswerResult | null>(null);
  const [outcomes, setOutcomes] = useState<Record<string, boolean | null>>({});
  const [bookmarked, setBookmarked] = useState(false);
  const [mastery, setMastery] = useState<Question["progress"]["mastery"]>("unknown");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(searchParams);
    params.delete("question"); params.delete("start");
    api.questions(params).then((items) => {
      const target = searchParams.get("question");
      const found = target ? items.findIndex((item) => item.id === target) : -1;
      const start = Math.max(0, Number(searchParams.get("start") ?? 1) - 1);
      setQuestions(items); setIndex(found >= 0 ? found : Math.min(start, Math.max(items.length - 1, 0)));
      setSelected([]); setResult(null); setOutcomes({});
    });
  }, [searchParams]);

  const question = questions?.[index];
  useEffect(() => { if (question) { setBookmarked(question.bookmarked); setMastery(question.progress.mastery); } }, [question?.id]);
  const progress = useMemo(() => questions?.length ? Math.round(index / questions.length * 100) : 0, [index, questions]);

  async function submit() {
    if (!question || (question.type !== "essay" && !selected.length)) return;
    const response = await api.submitPractice(question.id, selected);
    setResult(response); setOutcomes((current) => ({ ...current, [question.id]: response.correct }));
  }
  function move(next: number) { setIndex(next); setSelected([]); setResult(null); }
  async function saveMastery(next: Question["progress"]["mastery"]) {
    if (!question || saving) return; setSaving(true); setMastery(next);
    try { const response = await api.setMastery(question.id, next); setBookmarked(response.bookmarked); } finally { setSaving(false); }
  }
  async function toggleBookmark() {
    if (!question) return; const next = !bookmarked; setBookmarked(next);
    try { await api.setBookmark(question.id, next); } catch { setBookmarked(!next); }
  }

  if (!questions) return <Loading text="正在组织练习题…" />;
  if (!questions.length) return <div className="empty-state"><span>∅</span><h1>暂时没有符合条件的题目</h1><p>可以更换训练模块，或者先完成一些练习。</p><Link className="button primary" to="/question-bank">返回题库</Link></div>;
  if (index >= questions.length) {
    const values = Object.values(outcomes);
    const objective = values.filter((value) => value !== null);
    const correct = objective.filter(Boolean).length;
    const essays = values.filter((value) => value === null).length;
    const accuracy = objective.length ? Math.round(correct / objective.length * 100) : null;
    return <div className="result-hero"><span className="eyebrow">Practice complete</span><strong>{accuracy === null ? essays : `${accuracy}%`}</strong><h1>{objective.length ? `本轮客观题答对 ${correct}/${objective.length} 题` : `已完成 ${essays} 道开放式情景题`}</h1><p>{essays ? `本轮还对照了 ${essays} 道开放题的详细参考答案。` : accuracy !== null && accuracy >= 80 ? "知识结构正在变得稳定。" : "建议复盘解析后，再针对错题练一轮。"}</p><div className="button-row center"><Link className="button primary" to="/question-bank">返回题库</Link><Link className="button secondary" to="/wrong-questions">复习错题</Link></div></div>;
  }

  return <div className="practice-layout"><div className="practice-toolbar"><div><strong>{index + 1}<small> / {questions.length}</small></strong><div className="progress-line slim"><span style={{ width: `${progress}%` }}/></div></div><div className="toolbar-actions"><select value={index} onChange={(event) => move(Number(event.target.value))}>{questions.map((item, itemIndex) => <option value={itemIndex} key={item.id}>第 {itemIndex + 1} 题</option>)}</select><button className={`icon-button ${bookmarked ? "active" : ""}`} onClick={toggleBookmark}>{bookmarked ? "★ 已收藏" : "☆ 收藏"}</button></div></div>
    <QuestionCard question={question!} selected={selected} onChange={setSelected} disabled={Boolean(result)} correctOptions={result?.correct_options}/>
    {!result ? <button className="button primary wide" disabled={question!.type !== "essay" && !selected.length} onClick={submit}>{question!.type === "essay" ? "查看详细参考答案" : "提交答案"}</button> : <section className={`answer-panel ${result.correct === null ? "reference" : result.correct ? "success" : "danger"}`}><div className="answer-title"><span>{result.correct === null ? "↗" : result.correct ? "✓" : "×"}</span><div><small>ANSWER REVIEW</small><h3>{result.correct === null ? "参考答案与评分要点" : result.correct ? "回答正确" : "需要再想一层"}</h3></div></div>{result.correct !== null && <p>你的答案：{selected.join("、")}　正确答案：{result.correct_options.join("、")}</p>}<div className="explanation"><strong>{result.correct === null ? "详细参考答案" : "解析"}</strong><p>{result.explanation}</p></div><div className="mastery-row"><span>掌握程度</span><button className={mastery === "weak" ? "selected" : ""} disabled={saving} onClick={() => saveMastery("weak")}>没掌握</button><button className={mastery === "uncertain" ? "selected" : ""} disabled={saving} onClick={() => saveMastery("uncertain")}>有点模糊</button><button className={mastery === "mastered" ? "selected" : ""} disabled={saving} onClick={() => saveMastery("mastered")}>已掌握</button></div><button className="button primary" onClick={() => move(index + 1)}>下一题 →</button></section>}
  </div>;
}
