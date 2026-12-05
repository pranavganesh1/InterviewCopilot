import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./studio.css";

const goals = {
  "Project stories": ["Walk me through a project you’re proud of.", "Which decision was yours, and what changed because of it?"],
  "Technical reasoning": ["How would you speed up a slow search?", "How would you check that your change worked?"],
  "Behavioral practice": ["Tell me about a time a team plan changed.", "What did you personally do next?"],
};
const seed = [
  ["Chanakya", "What did you build for Campus Search?"],
  ["You", "I built the search index for our campus events app."],
  ["Chanakya", "What made you choose that indexing approach?"],
];
function useSaved(key, initial) {
  const [value, set] = useState(() => {
    try { return JSON.parse(localStorage.getItem("studio-preview:" + key)) ?? initial; }
    catch { return initial; }
  });
  useEffect(() => { localStorage.setItem("studio-preview:" + key, JSON.stringify(value)); }, [key, value]);
  return [value, set];
}
const routes = ["home", "dive", "practice", "feedback"];
function route() { return routes.includes(location.hash.slice(1)) ? location.hash.slice(1) : "home"; }
function go(page) { location.hash = page; }

function Studio() {
  const [page, setPage] = useState(route);
  const [goal, setGoal] = useSaved("goal", "Project stories");
  const [session, setSession] = useSaved("session", null);
  const [chat, setChat] = useSaved("chat", { turns: seed, status: "saved" });
  const [draft, setDraft] = useSaved("chat-draft", "");
  const [night, setNight] = useSaved("night", false);
  const [scenario, setScenario] = useState("Normal");
  const heading = useRef(null);
  const log = useRef(null);
  useEffect(() => {
    function navigate() { setPage(route()); }
    addEventListener("hashchange", navigate);
    return () => removeEventListener("hashchange", navigate);
  }, []);
  useEffect(() => { heading.current?.focus(); window.scrollTo(0, 0); }, [page]);
  useEffect(() => { if (log.current) log.current.scrollTop = log.current.scrollHeight; }, [page, chat]);
  useEffect(() => {
    if (chat.status !== "sending") return;
    const timer = setTimeout(() => setChat(current => {
      if (scenario === "Reply failed") return { ...current, status: "failed" };
      const followups = ["What alternative did you consider?", "How did you test that decision?", "What would you change for a second version?"];
      const index = current.turns.filter(([who]) => who === "You").length - 1;
      return { turns: [...current.turns, ["Chanakya", followups[index % followups.length]]], status: "saved" };
    }), 350);
    return () => clearTimeout(timer);
  }, [chat.status, scenario, setChat]);
  function start(followup = false) {
    const nextGoal = followup && session ? session.goal : goal;
    setSession({ goal: nextGoal, question: goals[nextGoal][Number(followup)], draft: "", done: false });
    go("practice");
  }
  function send(e) {
    e.preventDefault();
    if (!draft.trim() || chat.status !== "saved") return;
    setChat({ turns: [...chat.turns, ["You", draft.trim()]], status: "sending" });
    setDraft("");
  }
  function changeScenario(value) {
    setScenario(value);
    if (value === "Fresh chat") { setChat({ turns: [], status: "saved" }); setDraft(""); go("dive"); }
    if (value === "Reply failed") { setChat({ turns: seed.slice(0, 2), status: "failed" }); go("dive"); }
    if (value === "Feedback pending") {
      if (!session?.done) setSession({ goal, question: goals[goal][0], draft: "I indexed event titles so students could search our campus calendar.", done: true });
      go("feedback");
    }
    if (value === "Missing model" || value === "Loading") go("home");
  }
  const title = (value) => <h1 tabIndex="-1" ref={heading}>{value}</h1>;
  const active = session && !session.done;
  return <div className="studio" data-night={night}>
    <header><a className="brand" href="#home">Interview<span>Copilot</span></a>
      <nav aria-label="Studio"><a aria-current={page !== "dive" ? "page" : undefined} href="#home">Practice studio</a><a aria-current={page === "dive" ? "page" : undefined} href="#dive">Deep Dive</a></nav>
      <button className="theme" onClick={() => setNight(!night)} aria-label={night ? "Use light theme" : "Use dark theme"}>{night ? "☀" : "◐"}</button></header>
    <main>
      {page === "home" && <>
        <div className="mast">{title("Practice studio")}</div>
        <div className="desk">
          <section className="index" aria-label="Practice focus">
            <h2>Practice focus</h2>
            <div className="choices">{Object.keys(goals).map(g => <button key={g} aria-pressed={g === goal} onClick={() => setGoal(g)}>{g}<span aria-hidden="true">{g === goal ? "●" : "○"}</span></button>)}</div>
            {active && <p>Your new focus applies after this question.</p>}
          </section>
          <section className="question"><small>{active ? "In progress" : "Opening question"} / {active ? session.goal : goal}</small>
            <h2>{active ? session.question : goals[goal][0]}</h2>
            {scenario === "Loading" ? <p role="status">Loading your practice session…</p> : scenario === "Missing model" ? <p role="status">Practice needs a model connection. Select Normal in Preview controls to try the connected experience.</p> :
              <button className="primary" onClick={() => active ? go("practice") : start()}>{active ? "Resume practice" : "Start practice"} <span aria-hidden="true">→</span></button>}
          </section>
        </div>
        <a className="row" href="#dive"><div><small>Project conversation</small><h3>Campus Search</h3></div><p>{chat.turns.length ? <><strong>{chat.turns.at(-1)[0]}</strong> {chat.turns.at(-1)[1]}</> : "Start a project conversation"}</p><span aria-hidden="true">↗</span></a>
        {session?.done && <a className="row" href="#feedback">Review your last answer <span>→</span></a>}</>}
      {page === "dive" && <><small>Project conversation</small>{title("Campus Search")}
        <div className="thread" role="log" aria-label="Project conversation" ref={log}>{chat.turns.length ? chat.turns.map(([who, msg], i) => <div key={i} className={who === "You" ? "mine" : "theirs"}><small>{who}</small><p>{msg}</p></div>) : <div><h2>Where should we start?</h2><button onClick={() => setDraft("I want to explain my design decision.")}>My design decision</button></div>}</div>
        <div role="status">{chat.status === "sending" && "Chanakya is replying…"}{chat.status === "failed" && <>Your answer is saved. The reply failed. <button onClick={() => {setScenario("Normal"); setChat({...chat, status:"sending"});}}>Retry reply</button></>}</div>
        <form className="composer" onSubmit={send}><input aria-label="Message Chanakya" value={draft} onChange={e => setDraft(e.target.value)} placeholder="Message Chanakya…"/><button className="primary" disabled={!draft.trim() || chat.status !== "saved"}>Send</button></form></>}
      {page === "practice" && <><small>{session?.goal ?? goal}</small>{title("Practice room")}
        {active ? <section className="sheet"><h2>{session.question}</h2><label htmlFor="answer">Your answer</label><textarea id="answer" value={session.draft} onChange={e => setSession({...session, draft:e.target.value})} placeholder="Talk through what you did and why…"/><div className="actions"><button className="primary" disabled={!session.draft.trim()} onClick={() => {setSession({...session,done:true}); go("feedback");}}>Finish and review →</button><a href="#home">Save for later</a></div></section> : <button className="primary" onClick={() => start()}>Start a question</button>}</>}
      {page === "feedback" && <>{title("Practice feedback")}
        {scenario === "Feedback pending" ? <section role="status"><h2>Your feedback is being prepared.</h2><button onClick={() => setScenario("Normal")}>Show ready state</button></section> : session?.done ? <section className="sheet"><small>Sample coaching note</small><h2>Make the outcome concrete.</h2><p>Try closing with one observable result. What improved for the people using your work?</p><label>Your submitted answer</label><blockquote>{session.draft}</blockquote><button className="primary" onClick={() => start(true)}>Practise a follow-up →</button></section> : <section><h2>Finish a question to review your answer.</h2><button onClick={() => start()}>Start practice</button></section>}</>}
    </main><footer><details><summary>Preview controls</summary><label>Sample state <select value={scenario} onChange={e => changeScenario(e.target.value)}>{["Normal","Fresh chat","Loading","Missing model","Reply failed","Feedback pending"].map(s => <option key={s}>{s}</option>)}</select></label><p>Local prototype with scripted replies. Use sample answers.</p></details></footer>
  </div>;
}
createRoot(document.getElementById("root")).render(<Studio/>);
