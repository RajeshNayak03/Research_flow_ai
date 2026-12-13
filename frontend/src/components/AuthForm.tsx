"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Eye, EyeOff } from "lucide-react";
import { Button, Card, Field, inputCls } from "@/components/ui";
import { useApp } from "@/lib/store";
import { ApiError, forgotPassword, login, register as registerUser, resetPassword } from "@/lib/api";

type Kind = "login" | "signup" | "recover" | "reset";

const email = z.string().email("Enter a valid email address");
const password = z.string().min(10, "Use at least 10 characters");
const schemas = {
  login: z.object({ email, password: z.string().min(1, "Enter your password") }),
  signup: z.object({ name: z.string().min(2, "Enter your name"), email, password }),
  recover: z.object({ email }),
  reset: z.object({ password }),
};

const copy = {
  login: { title: "Sign in", cta: "Sign in", alt: <>New here? <Link className="text-primary underline" href="/signup">Create an account</Link></> },
  signup: { title: "Create your account", cta: "Create account", alt: <>Already have an account? <Link className="text-primary underline" href="/login">Sign in</Link></> },
  recover: { title: "Reset your password", cta: "Email me a link", alt: <Link className="text-primary underline" href="/login">Back to sign in</Link> },
  reset: { title: "Choose a new password", cta: "Save password", alt: <Link className="text-primary underline" href="/login">Back to sign in</Link> },
};

/** useSearchParams needs a Suspense boundary for static rendering. */
export function AuthForm({ kind }: { kind: Kind }) {
  return <Suspense><AuthFormInner kind={kind} /></Suspense>;
}

function AuthFormInner({ kind }: { kind: Kind }) {
  const router = useRouter();
  const signIn = useApp((s) => s.set);
  const [serverError, setServerError] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [needCode, setNeedCode] = useState(false); // two-factor sign-in: the password was right, now the app code
  const [code, setCode] = useState("");
  const [done, setDone] = useState("");
  const token = useSearchParams().get("token") ?? "";
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Record<string, string>>({
    resolver: zodResolver(schemas[kind] as z.ZodObject<Record<string, z.ZodString>>),
  });

  const onSubmit = async (v: Record<string, string>) => {
    setServerError("");
    try {
      if (kind === "recover") {
        await forgotPassword(v.email);
        return setDone("If an account uses that email, a reset link is on its way. It works for one hour.");
      }
      if (kind === "reset") {
        await resetPassword(token, v.password);
        return setDone("Password changed. You were signed out everywhere; sign in with the new password.");
      }
      if (kind === "signup") await registerUser(v.name, v.email, v.password);
      else await login(v.email, v.password, needCode ? code : undefined);
    } catch (e) {
      if (e instanceof ApiError && e.status === 428) { setNeedCode(true); return setServerError(""); }
      return setServerError((e as Error).message);
    }
    signIn({ signedIn: true });
    router.push(kind === "signup" ? "/onboarding" : "/app");
  };
  const err = (k: string) => errors[k]?.message as string | undefined;

  return (
    <main id="main" className="grid min-h-dvh place-items-center px-4 py-10">
      <div className="w-full max-w-sm">
        <Link href="/" className="mb-6 flex items-center justify-center gap-2 font-display text-xl">
          <span className="grid size-8 place-items-center rounded-lg bg-primary text-primary-ink">R</span> ResearchFlow
        </Link>
        <Card>
          <h1 className="text-2xl font-semibold">{copy[kind].title}</h1>
          <p className="mt-1 text-sm text-muted">One account per email. Signing in again with the same email continues your projects and documents.</p>
          {done ? (
            <p role="status" className="mt-5 rounded-lg bg-surface-2 p-3 text-sm">{done}</p>
          ) : kind === "reset" && !token ? (
            <p role="alert" className="mt-5 text-sm text-danger">This page needs the link from the reset email.</p>
          ) : (
            <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-5 flex flex-col gap-4">
              {kind === "signup" && (
                <Field label="Name" hint={err("name")}>
                  <input className={inputCls} autoComplete="name" aria-invalid={!!err("name")} {...register("name")} />
                </Field>
              )}
              {kind !== "reset" && <Field label="Email" hint={err("email")}>
                <input className={inputCls} type="email" autoComplete="email" aria-invalid={!!err("email")} {...register("email")} />
              </Field>}
              {kind !== "recover" && (
                <Field label={kind === "reset" ? "New password" : "Password"} hint={err("password") ?? (kind !== "login" ? "At least 10 characters." : undefined)}>
                  <span className="relative flex">
                    <input className={`${inputCls} flex-1 pr-11`} type={showPw ? "text" : "password"} autoComplete={kind === "login" ? "current-password" : "new-password"} aria-invalid={!!err("password")} {...register("password")} />
                    <button type="button" onClick={() => setShowPw((v) => !v)} className="absolute inset-y-0 right-0 grid w-10 place-items-center text-muted" aria-label={showPw ? "Hide password" : "Show password"} aria-pressed={showPw}>
                      {showPw ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                    </button>
                  </span>
                </Field>
              )}
              {needCode && (
                <Field label="Authenticator code" hint="The 6-digit code from your authenticator app.">
                  <input className={inputCls} inputMode="numeric" autoComplete="one-time-code" autoFocus value={code} onChange={(e) => setCode(e.target.value)} />
                </Field>
              )}
              {kind === "login" && <Link href="/recover" className="-mt-2 self-end text-xs text-primary underline">Forgot password?</Link>}
              {serverError && <p role="alert" className="text-sm text-danger">{serverError}</p>}
              <Button type="submit" disabled={isSubmitting}>{isSubmitting ? "Please wait…" : copy[kind].cta}</Button>
            </form>
          )}
        </Card>
        <p className="mt-4 text-center text-sm text-muted">{copy[kind].alt}</p>
      </div>
    </main>
  );
}
