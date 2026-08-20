import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../api/client";
import { Loading } from "../components/Loading";
import type { Track } from "../types";

export function QuestionBankPage() {
  const [tracks, setTracks] = useState<Track[] | null>(null);
  useEffect(() => { api.tracks().then(setTracks); }, []);
  if (!tracks) return <Loading />;
  return <div className="stack-lg">
    <section className="page-heading"><span className="eyebrow">Question bank</span><h1>先理解，再形成判断</h1><p>每道题提交后立即显示答案与解析；可标记掌握状态，自动沉淀你的复习路径。</p></section>
    <section className="focus-strip"><div><strong>专项复习</strong><span>优先处理已经暴露的知识缺口</span></div><Link to="/practice?status=wrong&shuffle=true">错题重练</Link><Link to="/practice?status=weak&shuffle=true">没掌握</Link><Link to="/practice?status=uncertain&shuffle=true">有点模糊</Link><Link to="/practice?status=bookmarked&shuffle=true">收藏题</Link></section>
    <div className="track-list">{tracks.map((track, index) => {
      const completion = Math.round(track.attempted_count / track.question_count * 100) || 0;
      return <article className="track-card" key={track.id}><div className="track-index">0{index + 1}</div><div className="track-main"><div className="track-title"><div><small>{track.id}</small><h2>{track.name}</h2></div><span>{track.question_count} 题</span></div><p>{track.description}</p><div className="progress-line"><span style={{ width: `${completion}%` }}/></div><div className="track-metrics"><span>进度 {track.attempted_count}/{track.question_count}</span><span>正确率 {track.accuracy}%</span><span>建议目标 {track.recommended_score}%</span></div><div className="button-row compact"><Link className="button primary" to={`/practice?track_id=${track.id}`}>顺序练习</Link><Link className="button ghost" to={`/practice?track_id=${track.id}&status=unseen`}>只练未做</Link><Link className="button ghost" to={`/practice?track_id=${track.id}&limit=10&shuffle=true`}>随机 10 题</Link></div></div></article>;
    })}</div>
  </div>;
}

