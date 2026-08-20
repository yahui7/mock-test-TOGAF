export function Loading({ text = "正在加载架构资料…" }: { text?: string }) {
  return <div className="loading"><span /><p>{text}</p></div>;
}

