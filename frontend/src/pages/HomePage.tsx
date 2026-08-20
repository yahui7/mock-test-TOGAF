import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import type { Overview, Track } from "../types";

export function HomePage() {
  const [data, setData] = useState<{ overview: Overview; tracks: Track[] } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    Promise.all([api.overview(), api.tracks()])
      .then(([overview, tracks]) => setData({ overview, tracks }))
      .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "无法连接后端服务"));
  }, []);
  if (error) return <div className="empty-state"><span>!</span><h1>后端服务连接失败</h1><p>{error}</p><p>请确认 TOGAF 后端正在 127.0.0.1:8001 运行，然后刷新页面。</p><button className="button primary" onClick={() => window.location.reload()}>重新加载</button></div>;
  if (!data) return <Loading />;
  return <div className="stack-xl">
    <section className="hero">
      <div className="hero-copy"><span className="eyebrow">Enterprise Architecture · Self-study</span><h1>把架构方法，练成<br/><em>判断能力</em></h1><p>从基础概念到场景决策，在 Foundation 与 Practitioner 两条路径中建立稳定的 TOGAF 知识结构。</p><div className="button-row"><Link className="button primary" to="/question-bank">开始学习</Link><Link className="button secondary" to="/exams">完整模考</Link></div></div>
      <div className="blueprint-card"><div className="blueprint-grid"/><span>YOUR PROGRESS</span><strong>{data.overview.accuracy}%</strong><p>累计正确率</p><div className="mini-rule"><span style={{ width: `${data.overview.accuracy}%` }}/></div><small>{data.overview.attempted_questions} / {data.overview.total_questions} 道题已覆盖</small></div>
    </section>
    <section className="metric-grid">
      <article><span>累计作答</span><strong>{data.overview.total_attempts}</strong><small>次练习与模考</small></article>
      <article><span>待复习错题</span><strong>{data.overview.wrong_questions}</strong><small>道知识缺口</small></article>
      <article><span>重点收藏</span><strong>{data.overview.bookmarks}</strong><small>道架构要点</small></article>
      <article><span>完成模考</span><strong>{data.overview.exams_completed}</strong><small>套模拟试卷</small></article>
    </section>
    <section><div className="section-heading"><div><span className="eyebrow">Learning paths</span><h2>选择你的训练层级</h2></div><Link to="/question-bank">查看全部练习 →</Link></div>
      <div className="path-grid">{data.tracks.map((track, index) => <article className={`path-card path-${index + 1}`} key={track.id}><span className="path-number">0{index + 1}</span><small>{track.id.toUpperCase()}</small><h3>{track.name.replace("TOGAF ", "")}</h3><p>{track.description}</p><div className="path-stats"><span>{track.question_count} 题</span><span>建议 {track.recommended_score}%</span><span>当前 {track.accuracy}%</span></div><Link className="text-link" to={`/practice?track_id=${track.id}`}>进入训练 →</Link></article>)}</div>
    </section>
    <section className="notice"><span>i</span><p>本应用使用原创模拟材料进行学习自测，不是 The Open Group 官方题库，也不代表正式考试规则或评分标准。</p></section>
  </div>;
}
