import { NavLink, Outlet } from "react-router-dom";

const links = [
  ["/", "总览"], ["/question-bank", "学习题库"], ["/exams", "模拟考试"],
  ["/wrong-questions", "错题"], ["/bookmarks", "收藏"], ["/statistics", "统计"]
];

export function Layout() {
  return <div className="app-shell">
    <header className="topbar">
      <NavLink to="/" className="brand"><span className="brand-mark">T</span><span><strong>TOGAF</strong><small>Architecture Lab</small></span></NavLink>
      <nav className="desktop-nav" aria-label="主导航">{links.map(([to, label]) => <NavLink key={to} to={to} end={to === "/"}>{label}</NavLink>)}</nav>
    </header>
    <main className="page-container"><Outlet /></main>
    <nav className="mobile-nav" aria-label="移动端导航">{links.slice(0, 5).map(([to, label]) => <NavLink key={to} to={to} end={to === "/"}>{label}</NavLink>)}</nav>
    <footer>原创学习材料 · 非 The Open Group 官方题库</footer>
  </div>;
}

