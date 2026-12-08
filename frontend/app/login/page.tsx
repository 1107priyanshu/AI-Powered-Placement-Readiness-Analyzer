"use client";

import { AuthCard, FieldError } from "@/components/auth/auth-card";
import { useAuth } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import { apiErrorMessage } from "@/lib/api-client";
import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

const schema = z.object({
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(8, "Password must be at least 8 characters."),
});

type LoginValues = z.infer<typeof schema>;

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const form = useForm<LoginValues>({ resolver: zodResolver(schema) });

  async function onSubmit(values: LoginValues) {
    setErrorMsg(null);
    try {
      await login(values.email, values.password);
      router.push("/dashboard");
    } catch (error) {
      setErrorMsg(apiErrorMessage(error));
    }
  }

  return (
    <AuthCard title="Sign in" subtitle="Access your resumes, ATS analyses, mock interviews, and learning roadmap.">
      <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
        <div>
          <Label htmlFor="email">Email</Label>
          <Input id="email" type="email" placeholder="student@university.edu" {...form.register("email")} />
          <FieldError message={form.formState.errors.email?.message} />
        </div>
        <div>
          <Label htmlFor="password">Password</Label>
          <Input id="password" type="password" placeholder="••••••••" {...form.register("password")} />
          <FieldError message={form.formState.errors.password?.message} />
        </div>
        <Button type="submit" className="w-full" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? "Signing in…" : "Sign in"}
        </Button>
        {errorMsg ? <p className="text-sm text-rose-200">{errorMsg}</p> : null}
      </form>
      <p className="mt-4 text-sm text-slate-400">
        New here?{" "}
        <Link className="text-sky-300 hover:underline" href="/register">
          Create an account
        </Link>
      </p>
    </AuthCard>
  );
}
