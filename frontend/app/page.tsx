import { LiveBackendCard } from "@/components/layout/live-backend-card";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Briefcase, Gauge, Mic, Route } from "lucide-react";
import Link from "next/link";

const features = [
  {
    icon: Gauge,
    title: "Explainable ATS Compatibility",
    text: "Compare your PDF or DOCX resume against any target job description with transparent scoring over skill coverage, TF-IDF similarity, structure, education, and experience.",
  },
  {
    icon: Briefcase,
    title: "Skill Gap Taxonomy",
    text: "See matched, partial, and missing skills normalized across aliases, plus priority levels and hands-on project suggestions.",
  },
  {
    icon: Mic,
    title: "AI Voice & Text Mock Interviews",
    text: "Practice HR, technical, resume-based, and job-specific interviews with real-time microphone waveform, live follow-ups, and 5-criterion rubric feedback.",
  },
  {
    icon: Route,
    title: "Personalized Learning Roadmap",
    text: "Convert missing skills into a weekly preparation schedule with exercises, mini-projects, and persisted completion tracking.",
  },
];

export default function LandingPage() {
  return (
    <div>
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5">
        <span className="font-display text-sm font-semibold">Placement Readiness Analyzer</span>
        <div className="flex gap-2">
          <Button variant="ghost" asChild>
            <Link href="/login">Sign in</Link>
          </Button>
          <Button asChild>
            <Link href="/register">Create account</Link>
          </Button>
        </div>
      </header>
      <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 pb-16 pt-8 lg:grid-cols-[1.2fr_0.8fr]">
        <div>
          <p className="text-xs uppercase tracking-[0.22em] text-sky-300">AI Placement Preparation Platform</p>
          <h1 className="mt-4 max-w-xl font-display text-4xl leading-tight md:text-6xl">
            Know what to fix before placement season.
          </h1>
          <p className="mt-5 max-w-xl text-base leading-7 text-slate-300">
            Upload your resume, analyze target job descriptions, identify missing skills, practice AI mock interviews,
            and track a personalized weekly roadmap — all backed by PostgreSQL and transparent ML scoring.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button size="lg" asChild>
              <Link href="/dashboard">Open workspace</Link>
            </Button>
            <Button size="lg" variant="secondary" asChild>
              <Link href="/register">Create free account</Link>
            </Button>
          </div>
        </div>
        <LiveBackendCard />
      </section>
      <section className="mx-auto grid max-w-6xl gap-4 px-4 pb-16 md:grid-cols-2">
        {features.map((feature) => {
          const Icon = feature.icon;
          return (
            <Card key={feature.title}>
              <CardHeader>
                <Icon className="mb-3 h-5 w-5 text-teal-200" />
                <CardTitle>{feature.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm leading-6 text-slate-300">{feature.text}</p>
              </CardContent>
            </Card>
          );
        })}
      </section>
      <section className="mx-auto max-w-6xl px-4 pb-16">
        <h2 className="font-display text-3xl">How it works</h2>
        <ol className="mt-6 grid gap-4 md:grid-cols-3">
          {[
            "Create an account and upload your PDF or DOCX resume to extract structured profile data.",
            "Paste a target job description or pick from the seeded role catalog to compute compatibility and skill gaps.",
            "Practice AI voice or text mock interviews, inspect your Placement Readiness Index, and track your weekly roadmap.",
          ].map((step, index) => (
            <li key={step} className="glass rounded-3xl p-5">
              <span className="font-display text-sky-300">0{index + 1}</span>
              <p className="mt-3 text-sm leading-6 text-slate-300">{step}</p>
            </li>
          ))}
        </ol>
      </section>
      <footer className="border-t border-white/10 px-4 py-8 text-center text-sm text-slate-400">
        Application-defined compatibility and readiness indicator. Not a guarantee of placement or hiring probability.
      </footer>
    </div>
  );
}
