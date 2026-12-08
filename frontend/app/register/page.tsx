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
  full_name: z.string().min(2, "Enter your full name."),
  email: z.string().email("Enter a valid email address."),
  university: z.string().optional(),
  password: z.string().min(8, "Password must be at least 8 characters."),
});

type RegisterValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const { register: registerAccount } = useAuth();
  const router = useRouter();
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const form = useForm<RegisterValues>({ resolver: zodResolver(schema) });

  async function onSubmit(values: RegisterValues) {
    setErrorMsg(null);
    try {
      await registerAccount(values);
      router.push("/dashboard");
    } catch (error) {
      setErrorMsg(apiErrorMessage(error));
    }
  }

  return (
    <AuthCard title="Create account" subtitle="Start tracking your placement readiness across resumes, skills, and interviews.">
      <form className="space-y-4" onSubmit={form.handleSubmit(onSubmit)}>
        <div>
          <Label htmlFor="full_name">Full name</Label>
          <Input id="full_name" placeholder="Asha Raman" {...form.register("full_name")} />
          <FieldError message={form.formState.errors.full_name?.message} />
        </div>
        <div>
          <Label htmlFor="email">Email</Label>
          <Input id="email" type="email" placeholder="asha@university.edu" {...form.register("email")} />
          <FieldError message={form.formState.errors.email?.message} />
        </div>
        <div>
          <Label htmlFor="university">University (optional)</Label>
          <Input id="university" placeholder="Institute of Technology" {...form.register("university")} />
        </div>
        <div>
          <Label htmlFor="password">Password</Label>
          <Input id="password" type="password" placeholder="At least 8 characters" {...form.register("password")} />
          <FieldError message={form.formState.errors.password?.message} />
        </div>
        <Button type="submit" className="w-full" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? "Creating account…" : "Create account"}
        </Button>
        {errorMsg ? <p className="text-sm text-rose-200">{errorMsg}</p> : null}
      </form>
      <p className="mt-4 text-sm text-slate-400">
        Already registered?{" "}
        <Link className="text-sky-300 hover:underline" href="/login">
          Sign in
        </Link>
      </p>
    </AuthCard>
  );
}
