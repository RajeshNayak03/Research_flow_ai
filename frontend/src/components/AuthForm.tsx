"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Eye, EyeOff, LogIn, Mail } from "lucide-react";
import { Button, Card, Field, inputCls } from "@/components/ui";
import { useApp } from "@/lib/store";

type Kind = "login" | "signup" | "recover";

const email = z.string().email("Enter a valid email address");
const password = z.string().min(10, "Use at least 10 characters");
const schemas = {
  login: z.object({ email, password: z.string().min(1, "Enter your password") }),
  signup: z.object({ name: z.string().min(2, "Enter your name"), email, password }),
  recover: z.object({ email }),
};

const copy = {
  login: { title: "Sign in", cta: "Sign in", alt: <>New here? <Link className="text-primary underline" href="/signup">Create an account</Link></> },
  signup: { title: "Create your account", cta: "Create account", alt: <>Already have an account? <Link className="text-primary underline" href="/login">Sign in</Link></> },
  recover: { title: "Reset your password", cta: "Send reset link", alt: <Link className="text-primary underline" href="/login">Back to sign in</Link> },
};

export function AuthForm({ kind }: { kind: Kind }) {
  const router = useRouter();
  const signIn = useApp((s) => s.set);
  const [sent, setSent] = useState(false);
  const [showPw, setShowPw] = useState(false);
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<Record<string, string>>({
    resolver: zodResolver(schemas[kind] as z.ZodObject<Record<string, z.ZodString>>),
  });

  const onSubmit = async () => {
    await new Promise((r) => setTimeout(r, 500)); // mock network call; real auth arrives in Phase 2
    if (kind === "recover") return setSent(true);
    signIn({ signedIn: true });
    router.push(kind === "signup" ? "/onboarding" : "/app");
  };

  const social = () => { signIn({ signedIn: true }); router.push("/app"); };
  const err = (k: string) => errors[k]?.message as string | undefined;

  return (
    <main id="main" className="grid min-h-dvh place-items-center px-4 py-10">
      <div className="w-full max-w-sm">
        <Link href="/" className="mb-6 flex items-center justify-center gap-2 font-display text-xl">
          <span className="grid size-8 place-items-center rounded-lg bg-primary text-primary-ink">R</span> ResearchFlow
        </Link>
        <Card>
          <h1 className="text-2xl font-semibold">{copy[kind].title}</h1>
          <p className="mt-1 text-sm text-muted">Development preview: any details work and nothing leaves your browser. Real sign-in arrives in Phase 2.</p>
          {sent ? (
            <p role="status" className="mt-5 rounded-lg bg-surface-2 p-3 text-sm">
              If an account exists for that email, a reset link is on its way. (In Phase 2 this goes through the local mail catcher.)
            </p>
          ) : (
            <form onSubmit={handleSubmit(onSubmit)} noValidate className="mt-5 flex flex-col gap-4">
              {kind === "signup" && (
                <Field label="Name" hint={err("name")}>
                  <input className={inputCls} autoComplete="name" aria-invalid={!!err("name")} {...register("name")} />
                </Field>
              )}
              <Field label="Email" hint={err("email")}>
                <input className={inputCls} type="email" autoComplete="email" aria-invalid={!!err("email")} {...register("email")} />
              </Field>
              {kind !== "recover" && (
                <Field label="Password" hint={err("password") ?? (kind === "signup" ? "At least 10 characters." : undefined)}>
                  <span className="relative flex">
                    <input className={`${inputCls} flex-1 pr-11`} type={showPw ? "text" : "password"} autoComplete={kind === "login" ? "current-password" : "new-password"} aria-invalid={!!err("password")} {...register("password")} />
                    <button type="button" onClick={() => setShowPw((v) => !v)} className="absolute inset-y-0 right-0 grid w-10 place-items-center text-muted" aria-label={showPw ? "Hide password" : "Show password"} aria-pressed={showPw}>
                      {showPw ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                    </button>
                  </span>
                </Field>
              )}
              {kind === "login" && <Link href="/recover" className="-mt-2 self-end text-xs text-primary underline">Forgot password?</Link>}
              <Button type="submit" disabled={isSubmitting}>{isSubmitting ? "Please wait…" : copy[kind].cta}</Button>
            </form>
          )}
          {kind !== "recover" && !sent && (
            <>
              <div className="my-4 flex items-center gap-3 text-xs text-muted"><span className="h-px flex-1 bg-line" />or<span className="h-px flex-1 bg-line" /></div>
              <div className="grid gap-2">
                <Button variant="secondary" onClick={social}><Mail className="size-4" /> Continue with Google</Button>
                <Button variant="secondary" onClick={social}><LogIn className="size-4" /> Continue with GitHub</Button>
              </div>
            </>
          )}
        </Card>
        <p className="mt-4 text-center text-sm text-muted">{copy[kind].alt}</p>
      </div>
    </main>
  );
}
