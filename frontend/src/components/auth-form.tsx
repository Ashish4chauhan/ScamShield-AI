"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeft, ArrowRight, ShieldCheck } from "lucide-react";

const API = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const loginSchema = z.object({ name: z.string().optional(), email: z.email("Enter a valid email address."), password: z.string().min(1, "Enter your password.").max(128) });
const registerSchema = z.object({ name: z.string().trim().min(1, "Enter your name.").max(80), email: z.email("Enter a valid email address."), password: z.string().min(12, "Use at least 12 characters.").max(128) });

type AuthValues = { name?: string; email: string; password: string };

export default function AuthForm({ mode }: { mode: "login" | "register" }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const router = useRouter();
  const isRegister = mode === "register";
  const form = useForm<AuthValues>({
    resolver: zodResolver(isRegister ? registerSchema : loginSchema),
    defaultValues: isRegister ? { name: "", email: "", password: "" } : { email: "", password: "" },
  });

  async function submit(values: AuthValues) {
    setError(""); setBusy(true);
    try {
      const response = await fetch(`${API}/api/v1/auth/${mode === "register" ? "register" : "login"}`, {
        method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify(isRegister ? values : { email: values.email, password: values.password }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "We could not sign you in.");
      router.replace("/"); router.refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The API could not be reached.");
    } finally { setBusy(false); }
  }

  return <main className="auth-shell">
    <Link className="auth-back" href="/"><ArrowLeft size={14} /> Back to scanner</Link>
    <section className="auth-card">
      <div className="auth-brand"><div className="brand-mark"><ShieldCheck size={20} /></div><span>ScamShield <b>AI</b></span></div>
      <div className="auth-eyebrow">SECURE PERSONAL WORKSPACE</div>
      <h1>{isRegister ? "Create your account" : "Welcome back"}</h1>
      <p className="auth-intro">{isRegister ? "Save your scan history privately and review your personal risk trends." : "Sign in to see your scan history and continue checking suspicious content."}</p>
      <form onSubmit={form.handleSubmit(submit)} className="auth-form">
        {isRegister && <label>Name<input autoComplete="name" {...form.register("name")} placeholder="Your name" />{form.formState.errors.name && <small>{form.formState.errors.name.message}</small>}</label>}
        <label>Email address<input type="email" autoComplete="email" {...form.register("email")} placeholder="you@example.com" />{form.formState.errors.email && <small>{form.formState.errors.email.message}</small>}</label>
        <label>Password<input type="password" autoComplete={isRegister ? "new-password" : "current-password"} {...form.register("password")} placeholder={isRegister ? "At least 12 characters" : "Your password"} />{form.formState.errors.password && <small>{form.formState.errors.password.message}</small>}</label>
        {error && <div className="auth-error" role="alert">{error}</div>}
        <button className="primary-button auth-submit" disabled={busy}>{busy ? <i className="spinner" /> : null}{isRegister ? "Create account" : "Sign in"}<ArrowRight size={14} /></button>
      </form>
      <div className="auth-switch">{isRegister ? "Already have an account?" : "New to ScamShield?"} <Link href={isRegister ? "/login" : "/register"}>{isRegister ? "Sign in" : "Create an account"}</Link></div>
      <div className="auth-security"><ShieldCheck size={13} /> Passwords are hashed with Argon2id. Session cookies are HTTP-only.</div>
    </section>
    <div className="auth-footnote">ScamShield AI <span>·</span> Your scans are private to your account.</div>
  </main>;
}
