import type { Question } from "../types";

interface Props {
  question: Question;
  selected: string[];
  onChange: (next: string[]) => void;
  disabled?: boolean;
  correctOptions?: string[];
  showScenario?: boolean;
}

export function QuestionCard({ question, selected, onChange, disabled, correctOptions, showScenario = true }: Props) {
  return <section className="question-card">
    <div className="question-meta"><span>{question.track_name}</span><span>{question.source_set.replace("-", " · Set ")}</span>{question.progress.attempts > 0 && <span>已作答 {question.progress.attempts} 次</span>}</div>
    {showScenario && question.scenario && <div className="scenario-box"><strong>场景</strong><p>{question.scenario}</p></div>}
    <h2>{question.content}</h2>
    {question.type === "essay" ? <div className="essay-hint"><strong>开放式情景题</strong><p>建议先按“阶段与目标—利益相关者与约束—行动顺序—交付物与治理记录”组织答案，再查看参考答案。</p></div> : <div className="option-list">{question.options.map((option) => {
      const isSelected = selected.includes(option.key);
      const isCorrect = correctOptions?.includes(option.key);
      const isWrong = Boolean(correctOptions && isSelected && !isCorrect);
      return <button type="button" key={option.key} disabled={disabled} className={`option ${isSelected ? "selected" : ""} ${isCorrect ? "correct" : ""} ${isWrong ? "wrong" : ""}`} onClick={() => onChange([option.key])}>
        <span className="option-key">{option.key}</span><span>{option.content}</span>
      </button>;
    })}</div>}
  </section>;
}
