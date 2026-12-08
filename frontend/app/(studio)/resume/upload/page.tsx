"use client";

import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Textarea } from "@/components/ui/input";
import { api, apiErrorMessage } from "@/lib/api-client";
import type { ResumeDetailResponse } from "@/types/api";
import Link from "next/link";
import { useState } from "react";

export default function ResumeUploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [detail, setDetail] = useState<ResumeDetailResponse | null>(null);

  // Editable review state
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [summary, setSummary] = useState("");
  const [skillsText, setSkillsText] = useState("");

  function onFile(file: File | undefined) {
    setMessage(null);
    if (!file) return;
    const allowed = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"];
    const extensionOk = file.name.toLowerCase().endsWith(".pdf") || file.name.toLowerCase().endsWith(".docx");
    if (!extensionOk || (file.type && !allowed.includes(file.type) && file.type !== "application/octet-stream")) {
      setSelectedFile(null);
      setFileError("Choose a valid PDF or DOCX file.");
      return;
    }
    if (file.size > 8 * 1024 * 1024) {
      setSelectedFile(null);
      setFileError("Files must be 8 MB or smaller.");
      return;
    }
    setFileError(null);
    setSelectedFile(file);
  }

  async function handleUpload() {
    if (!selectedFile) return;
    setUploading(true);
    setMessage(null);
    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      const res = await api.post<ResumeDetailResponse>("/api/v1/resume/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setDetail(res.data);
      setFullName(res.data.profile?.full_name ?? "");
      setEmail(res.data.profile?.email ?? "");
      setPhone(res.data.profile?.phone ?? "");
      setSummary(res.data.profile?.summary ?? "");
      setSkillsText(res.data.skills.join(", "));
      setMessage(`Resume parsed (${res.data.resume.parse_status}). Review extracted details below.`);
    } catch (error) {
      setMessage(apiErrorMessage(error));
    } finally {
      setUploading(false);
    }
  }

  async function handleSaveReview() {
    if (!detail) return;
    setSaving(true);
    setMessage(null);
    try {
      const skills = skillsText
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const res = await api.patch<ResumeDetailResponse>(`/api/v1/resume/${detail.resume.id}/profile`, {
        full_name: fullName || null,
        email: email || null,
        phone: phone || null,
        summary: summary || null,
        skills,
      });
      setDetail(res.data);
      setMessage("Saved reviewed profile and skills to PostgreSQL.");
    } catch (error) {
      setMessage(apiErrorMessage(error));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Resume"
        title="Upload & review resume"
        description="Upload a PDF or DOCX resume. Text is extracted using PyMuPDF (with OCR fallback for scanned PDFs) or python-docx, then structured into JSON for your review."
      />
      <Card>
        <CardContent className="space-y-4 pt-5">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-3xl border border-dashed border-sky-300/40 bg-sky-400/5 px-6 py-10 text-center">
            <span className="font-display text-xl">Select PDF or DOCX</span>
            <span className="mt-2 text-sm text-slate-300">Maximum 8 MB. Stored privately under your account.</span>
            <input
              className="mt-4 text-sm"
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              onChange={(event) => onFile(event.target.files?.[0])}
            />
          </label>
          {selectedFile ? <p className="text-sm text-teal-200">Selected: {selectedFile.name}</p> : null}
          {fileError ? <p className="text-sm text-rose-200">{fileError}</p> : null}
          <div className="flex flex-wrap gap-3">
            <Button type="button" onClick={handleUpload} disabled={!selectedFile || uploading}>
              {uploading ? "Uploading & parsing…" : "Upload & extract"}
            </Button>
            {detail ? (
              <Button type="button" variant="secondary" asChild>
                <Link href="/jobs/new">Next: Add job description →</Link>
              </Button>
            ) : null}
          </div>
          {message ? <p className="text-sm text-slate-200">{message}</p> : null}
        </CardContent>
      </Card>

      {detail ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Review extracted contact & skills</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label htmlFor="rev_name">Extracted name</Label>
                <Input id="rev_name" value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <Label htmlFor="rev_email">Email</Label>
                  <Input id="rev_email" value={email} onChange={(e) => setEmail(e.target.value)} />
                </div>
                <div>
                  <Label htmlFor="rev_phone">Phone</Label>
                  <Input id="rev_phone" value={phone} onChange={(e) => setPhone(e.target.value)} />
                </div>
              </div>
              <div>
                <Label htmlFor="rev_summary">Summary</Label>
                <Textarea id="rev_summary" value={summary} onChange={(e) => setSummary(e.target.value)} />
              </div>
              <div>
                <Label htmlFor="rev_skills">Skills (comma-separated)</Label>
                <Textarea id="rev_skills" value={skillsText} onChange={(e) => setSkillsText(e.target.value)} />
              </div>
              <Button type="button" onClick={handleSaveReview} disabled={saving}>
                {saving ? "Saving…" : "Confirm & save changes"}
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Structured JSON sections</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 text-sm text-slate-300">
              <div>
                <p className="mb-2 font-medium text-white">Detected skills ({detail.skills.length})</p>
                <div className="flex flex-wrap gap-2">
                  {detail.skills.length ? detail.skills.map((s) => <Badge key={s}>{s}</Badge>) : <span>None detected</span>}
                </div>
              </div>
              <div>
                <p className="mb-1 font-medium text-white">Education</p>
                <ul className="list-disc space-y-1 pl-5">
                  {(detail.profile?.education ?? []).map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                  {!(detail.profile?.education ?? []).length ? <li className="text-slate-400">Not found in resume</li> : null}
                </ul>
              </div>
              <div>
                <p className="mb-1 font-medium text-white">Experience</p>
                <ul className="list-disc space-y-1 pl-5">
                  {(detail.profile?.experience ?? []).slice(0, 6).map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                  {!(detail.profile?.experience ?? []).length ? <li className="text-slate-400">Not found in resume</li> : null}
                </ul>
              </div>
              <div>
                <p className="mb-1 font-medium text-white">Projects</p>
                <ul className="list-disc space-y-1 pl-5">
                  {(detail.profile?.projects ?? []).slice(0, 6).map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                  {!(detail.profile?.projects ?? []).length ? <li className="text-slate-400">Not found in resume</li> : null}
                </ul>
              </div>
              <div>
                <p className="mb-1 font-medium text-white">Certifications</p>
                <ul className="list-disc space-y-1 pl-5">
                  {(detail.profile?.certifications ?? []).slice(0, 6).map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                  {!(detail.profile?.certifications ?? []).length ? <li className="text-slate-400">Not found in resume</li> : null}
                </ul>
              </div>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}
