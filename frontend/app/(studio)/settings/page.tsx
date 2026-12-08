"use client";

import { useAuth } from "@/components/auth/auth-provider";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { api, apiErrorMessage } from "@/lib/api-client";
import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

const schema = z.object({
  current_password: z.string().min(8, "Enter your current password."),
  new_password: z.string().min(8, "New password must be at least 8 characters."),
});

type PasswordValues = z.infer<typeof schema>;

export default function SettingsPage() {
  const { logout } = useAuth();
  const [message, setMessage] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [retainAudio, setRetainAudio] = useState(false);

  const form = useForm<PasswordValues>({ resolver: zodResolver(schema) });

  async function onSubmit(values: PasswordValues) {
    setMessage(null);
    setErrorMsg(null);
    try {
      const res = await api.post<{ detail: string }>("/api/v1/auth/password", values);
      setMessage(res.data.detail);
      form.reset();
    } catch (err) {
      setErrorMsg(apiErrorMessage(err));
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Settings"
        title="Security & privacy settings"
        description="Update your password, control audio transcript preferences, or sign out."
      />
      <Card>
        <CardHeader>
          <CardTitle>Change password</CardTitle>
        </CardHeader>
        <CardContent>
          <form className="grid max-w-lg gap-4" onSubmit={form.handleSubmit(onSubmit)}>
            <div>
              <Label htmlFor="current_password">Current password</Label>
              <Input id="current_password" type="password" {...form.register("current_password")} />
            </div>
            <div>
              <Label htmlFor="new_password">New password</Label>
              <Input id="new_password" type="password" {...form.register("new_password")} />
            </div>
            <Button type="submit" disabled={form.formState.isSubmitting}>
              {form.formState.isSubmitting ? "Updating…" : "Update password"}
            </Button>
            {message ? <p className="text-sm text-teal-200">{message}</p> : null}
            {errorMsg ? <p className="text-sm text-rose-200">{errorMsg}</p> : null}
          </form>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Interview audio privacy</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4 text-sm leading-6 text-slate-300">
          <label className="flex items-center gap-3">
            <input
              type="checkbox"
              checked={retainAudio}
              onChange={(e) => setRetainAudio(e.target.checked)}
            />
            Allow transcript retention for voice mock interviews (raw audio recordings are never stored on disk).
          </label>
          <Button variant="secondary" onClick={logout}>
            Sign out of this device
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
