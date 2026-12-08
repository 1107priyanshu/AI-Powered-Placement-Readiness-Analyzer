/**
 * Sample interface data for layout preview only.
 * These values are not fetched from the API and are not model predictions.
 */
export const sampleMetrics = [
  { label: "Resume readiness", value: "72", hint: "Sample layout" },
  { label: "Skill coverage", value: "64", hint: "Sample layout" },
  { label: "Interview practice", value: "58", hint: "Sample layout" },
  { label: "Preparation", value: "41", hint: "Sample layout" },
];

export const sampleTrend = [
  { week: "W1", index: 42 },
  { week: "W2", index: 48 },
  { week: "W3", index: 51 },
  { week: "W4", index: 57 },
  { week: "W5", index: 63 },
];

export const sampleSkills = [
  { name: "Python", status: "Matched", coverage: 90, priority: "Keep" },
  { name: "SQL", status: "Partial", coverage: 55, priority: "Medium" },
  { name: "System design", status: "Missing", coverage: 15, priority: "High" },
  { name: "React", status: "Matched", coverage: 80, priority: "Keep" },
  { name: "Docker", status: "Missing", coverage: 10, priority: "High" },
];

export const sampleResumes = [
  { name: "asha_raman_swe.pdf", status: "Parsed", updated: "12 Mar 2026" },
  { name: "asha_data_analyst.docx", status: "Stored", updated: "02 Mar 2026" },
];

export const sampleInterviews = [
  { role: "Backend intern", type: "Technical", mode: "Text", status: "Completed", score: "Preview" },
  { role: "Product analyst", type: "HR", mode: "Text", status: "Completed", score: "Preview" },
];

export const sampleQuestions = [
  { rubric: "Technical accuracy", score: 70 },
  { rubric: "Relevance", score: 76 },
  { rubric: "Completeness", score: 62 },
  { rubric: "Communication clarity", score: 80 },
  { rubric: "Problem solving", score: 66 },
];

export const sampleWeeks = [
  {
    week: "Week 1",
    tasks: [
      { title: "SQL joins and indexing", hours: "4 hours", priority: "High", done: true },
      { title: "Explain a query plan", hours: "2 hours", priority: "Medium", done: false },
    ],
  },
  {
    week: "Week 2",
    tasks: [
      { title: "Containerize a small API", hours: "6 hours", priority: "High", done: false },
      { title: "Docker interview prompts", hours: "1 hour", priority: "Medium", done: false },
    ],
  },
];

export const sampleRoadmap = [
  { week: 1, title: "SQL joins and indexing", type: "Topic", priority: "High", hours: 4, done: true },
  { week: 1, title: "Explain a query plan", type: "Exercise", priority: "Medium", hours: 2, done: false },
  { week: 2, title: "Containerize a small API", type: "Project", priority: "High", hours: 6, done: false },
  { week: 2, title: "Docker interview prompts", type: "Question", priority: "Medium", hours: 1, done: false },
];

export const sampleActivity = [
  { when: "Today", text: "Opened the readiness layout preview" },
  { when: "Yesterday", text: "Reviewed a sample skill-gap table" },
  { when: "Mon", text: "Looked at a sample interview report" },
];

export const sampleBreakdown = [
  { label: "Skill match", value: 68 },
  { label: "Semantic similarity", value: 74 },
  { label: "Project relevance", value: 61 },
  { label: "Resume structure", value: 82 },
  { label: "Education alignment", value: 77 },
  { label: "Experience alignment", value: 59 },
];
