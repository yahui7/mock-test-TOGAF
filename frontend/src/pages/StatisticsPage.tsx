import { useEffect, useState } from "react";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import type { Overview, Track } from "../types";

export function StatisticsPage() {
  const [data, setData] = useState<{ overview: Overview; tracks: Track[] } | null>(null);
  useEffect(() => { Promise.all([api.overview(), api.tracks()]).then(([overview, tracks]) => setData({ overview, tracks })); }, []);
  if (!data) return <Loading />;
  return <div className="stack-lg"><section className="page-heading"><span className="eyebrow">Learning analytics</span><h1>看见知识结构的变化</h1><p>用覆盖度、正确率和错题数量安排下一轮复习，而不是只追求刷题数量。</p></section><section className="metric-grid"><article><span>题库覆盖</span><strong>{data.overview.attempted_questions}</strong><small>共 {data.overview.total_questions} 题</small></article><article><span>累计正确率</span><strong>{data.overview.accuracy}%</strong><small>{data.overview.correct_attempts} 次正确</small></article><article><span>错题数量</span><strong>{data.overview.wrong_questions}</strong><small>建议持续复习</small></article><article><span>模考次数</span><strong>{data.overview.exams_completed}</strong><small>套已交卷</small></article></section>
    <section className="analytics-card"><div className="section-heading"><div><span className="eyebrow">Track performance</span><h2>分层级表现</h2></div></div>{data.tracks.map((track) => <div className="analytics-row" key={track.id}><div><small>{track.id}</small><strong>{track.name}</strong><span>已覆盖 {track.attempted_count}/{track.question_count}</span></div><div className="analytics-bar"><span style={{ width: `${track.accuracy}%` }}/><i style={{ left: `${track.recommended_score}%` }}/></div><strong>{track.accuracy}%</strong></div>)}<p className="legend">竖线表示题库建议目标，不代表官方评分标准。</p></section>
  </div>;
}

