import { Card, CardContent } from "@/components/ui/card";

export function MetricCard({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <Card>
      <CardContent className="pt-5">
        <p className="text-sm text-slate-400">{label}</p>
        <p className="mt-2 font-display text-3xl">{value}</p>
        <p className="mt-2 text-xs text-teal-200">{hint}</p>
      </CardContent>
    </Card>
  );
}

export function ScoreGauge({ value, caption }: { value: number; caption: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  const angle = (clamped / 100) * 180;
  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 200 120" className="w-56">
        <path d="M20 100 A80 80 0 0 1 180 100" fill="none" stroke="rgba(255,255,255,0.12)" strokeWidth="14" strokeLinecap="round" />
        <path
          d="M20 100 A80 80 0 0 1 180 100"
          fill="none"
          stroke="url(#gauge)"
          strokeWidth="14"
          strokeLinecap="round"
          strokeDasharray={`${(angle / 180) * 251} 251`}
        />
        <defs>
          <linearGradient id="gauge" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#38bdf8" />
            <stop offset="55%" stopColor="#8b5cf6" />
            <stop offset="100%" stopColor="#2dd4bf" />
          </linearGradient>
        </defs>
        <text x="100" y="92" textAnchor="middle" fill="white" fontSize="32" fontFamily="var(--font-display)">
          {clamped}
        </text>
      </svg>
      <p className="text-sm text-slate-300">{caption}</p>
    </div>
  );
}

export function ScoreRow({ label, value }: { label: string; value: number }) {
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-sm">
        <span>{label}</span>
        <span className="text-teal-200">{value}</span>
      </div>
      <div className="h-2 rounded-full bg-white/10">
        <div className="h-2 rounded-full bg-gradient-to-r from-sky-400 to-teal-300" style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}
