"use client";

import { useAuth } from "@/components/auth/auth-provider";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { UserPublic } from "@/types/api";
import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

const schema = z.object({
  full_name: z.string().min(2, "Name is required."),
  phone: z.string().optional(),
  university: z.string().optional(),
  degree: z.string().optional(),
  graduation_year: z.union([z.coerce.number().min(1980).max(2040), z.literal("")]).optional(),
  headline: z.string().max(240).optional(),
});

type ProfileFormValues = z.infer<typeof schema>;

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const [message, setMessage] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const form = useForm<ProfileFormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      full_name: user?.full_name ?? "",
      phone: user?.phone ?? "",
      university: user?.university ?? "",
      degree: user?.degree ?? "",
      graduation_year: user?.graduation_year ?? "",
      headline: user?.headline ?? "",
    },
  });

  useEffect(() => {
    if (user) {
      form.reset({
        full_name: user.full_name,
        phone: user.phone ?? "",
        university: user.university ?? "",
        degree: user.degree ?? "",
        graduation_year: user.graduation_year ?? "",
        headline: user.headline ?? "",
      });
    }
  }, [user, form]);

  async function onSubmit(values: ProfileFormValues) {
    setMessage(null);
    setErrorMsg(null);
    try {
      const res = await api.patch<UserPublic>("/api/v1/auth/profile", {
        full_name: values.full_name,
        phone: values.phone || null,
        university: values.university || null,
        degree: values.degree || null,
        graduation_year: values.graduation_year === "" ? null : Number(values.graduation_year) || null,
        headline: values.headline || null,
      });
      setUser(res.data);
      setMessage("Profile saved.");
    } catch (err) {
      setErrorMsg(apiErrorMessage(err));
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow="Account"
        title="Student profile"
        description="Manage your academic profile stored in PostgreSQL."
      />
      <Card>
        <CardContent className="pt-5">
          <form className="grid gap-4 md:grid-cols-2" onSubmit={form.handleSubmit(onSubmit)}>
            <div>
              <Label htmlFor="full_name">Name</Label>
              <Input id="full_name" {...form.register("full_name")} />
            </div>
            <div>
              <Label htmlFor="phone">Phone</Label>
              <Input id="phone" {...form.register("phone")} />
            </div>
            <div>
              <Label htmlFor="university">University</Label>
              <Input id="university" {...form.register("university")} />
            </div>
            <div>
              <Label htmlFor="degree">Degree</Label>
              <Input id="degree" {...form.register("degree")} />
            </div>
            <div>
              <Label htmlFor="graduation_year">Graduation year</Label>
              <Input id="graduation_year" type="number" {...form.register("graduation_year")} />
            </div>
            <div>
              <Label htmlFor="headline">Headline</Label>
              <Input id="headline" placeholder="Final-year CS student targeting Backend Roles" {...form.register("headline")} />
            </div>
            <div className="md:col-span-2">
              <Button type="submit" disabled={form.formState.isSubmitting}>
                {form.formState.isSubmitting ? "Saving…" : "Save profile"}
              </Button>
              {message ? <p className="mt-3 text-sm text-teal-200">{message}</p> : null}
              {errorMsg ? <p className="mt-3 text-sm text-rose-200">{errorMsg}</p> : null}
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
