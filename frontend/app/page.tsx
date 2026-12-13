"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { ArrowRight, Eye, EyeOff, KeyRound, LoaderCircle, Play, UserRound } from "lucide-react";
import { api, ApiError, Account, message } from "./data";
import { Brand } from "./identity";
import { Dashboard } from "./dashboard";

function SignIn({ demo, onLogin }: { demo: boolean; onLogin: (user: Account) => void }) {
  const [signup, setSignup] = useState(false);
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function submit(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    const body = event ? Object.fromEntries(new FormData(event.currentTarget)) :
      { username: "Atlas", password: "demo-clan" };
    setBusy(true);
    setError("");
    setNotice("");
    try {
      if (event && signup) {
        await api("auth/register", body);
        setNotice("Request sent. A clan admin needs to approve your account before you sign in.");
        setSignup(false);
      } else {
        await api("auth/login", body);
        onLogin(await api<Account>("auth/me"));
      }
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }

  return <main className="login">
    <div className="login-card">
      <div className="login-scene" role="img" aria-label="Mountain citadel at sunset" />
      <div className="login-body">
        <Brand />
        <h1>{signup ? "Request access" : "Welcome back"}</h1>
        <p>{signup ? "Use the player tag on your clan roster." : "Sign in to see what’s changed in your clan."}</p>
        {notice && <p className="success" role="status">{notice}</p>}
        {error && <p className="error" role="alert">{error}</p>}
        <form onSubmit={submit} key={signup ? "new" : "returning"}>
          {signup && <label>Player tag<input name="player_tag" required maxLength={32} placeholder="#YOURTAG" /></label>}
          <label>Username<span className="field"><UserRound size={17} /><input name="username" required autoComplete="username"
            minLength={signup ? 3 : 1} maxLength={128} placeholder="Enter your username" /></span></label>
          <label>Password<span className="field"><KeyRound size={17} />
            <input name="password" type={visible ? "text" : "password"} required minLength={signup ? 8 : 1}
              autoComplete={signup ? "new-password" : "current-password"} placeholder={signup ? "At least 8 characters" : "Enter your password"} />
            <button type="button" className="reveal" aria-label={visible ? "Hide password" : "Show password"} onClick={() => setVisible(!visible)}>
              {visible ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </span></label>
          <button className="primary" disabled={busy}>{signup ? "Send request" : "Sign in"} <ArrowRight size={17}/></button>
        </form>
        {demo && !signup && <button className="secondary demo-login" disabled={busy} onClick={() => submit()}>
          <Play size={15} /> Explore demo
        </button>}
        <p className="switch-auth">{signup ? "Already approved?" : "New to the clan?"}{" "}
          <button className="link" onClick={() => {setSignup(!signup); setNotice(""); setError(""); setVisible(false);}}>
            {signup ? "Sign in" : "Request access"}
          </button>
        </p>
      </div>
    </div>
  </main>;
}

export default function Home() {
  const [account, setAccount] = useState<Account | null>(null);
  const [demo, setDemo] = useState(false);
  const [checking, setChecking] = useState(true);
  const [error, setError] = useState("");

  const checkSession = useCallback(async () => {
    setError("");
    setChecking(true);
    try {
      const health = await api<{ demo: boolean }>("health");
      setDemo(health.demo);
      setAccount(await api<Account>("auth/me"));
    } catch (e) {
      if (!(e instanceof ApiError && e.status === 401)) setError(message(e));
    } finally {
      setChecking(false);
    }
  }, []);

  useEffect(() => {
    void checkSession();
    const expire = () => setAccount(null);
    window.addEventListener("session-expired", expire);
    return () => window.removeEventListener("session-expired", expire);
  }, [checkSession]);

  async function logout() {
    await api("auth/logout", {});
    window.history.replaceState(null, "", "/");
    setAccount(null);
  }

  if (checking) return <main className="center"><LoaderCircle className="spin" aria-label="Connecting" /></main>;
  if (error) return <main className="center"><Brand /><p role="alert">{error}</p><button className="primary" onClick={checkSession}>Try again</button></main>;
  if (!account) return <SignIn demo={demo} onLogin={setAccount} />;
  return <Dashboard user={account} demo={demo} logout={logout} />;
}
