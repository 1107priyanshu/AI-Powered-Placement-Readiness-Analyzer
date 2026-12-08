"use client";

import { api, apiErrorMessage } from "@/services/api";
import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm, type FieldValues, type UseFormReturn } from "react-hook-form";
import type { ZodType } from "zod";

export function useValidatedAction<T extends FieldValues>(schema: ZodType<T>, path: string, method: "post" | "patch" = "post") {
  const form = useForm<T>({ resolver: zodResolver(schema) });
  const [message, setMessage] = useState<string | null>(null);

  async function onSubmit(values: T) {
    setMessage(null);
    try {
      await api.request({ url: path, method, data: values });
      setMessage("The server accepted the request.");
    } catch (error) {
      setMessage(apiErrorMessage(error));
    }
  }

  return { form: form as UseFormReturn<T>, message, onSubmit };
}
