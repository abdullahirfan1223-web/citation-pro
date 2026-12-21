"use client";

import { useEffect, useState } from "react";
import {
  Globe,
  CheckCircle2,
  Clock,
  XCircle,
  Sparkles,
  Terminal,
  AlertTriangle,
  ShieldCheck,
} from "lucide-react";
import NapForm from "./components/NapForm";
import CitationTable from "./components/CitationTable";
import {
  AgentStatus,
  CitationItem,
  NapData,
  extractNap,
  getReport,
  getStatus,
  resumeAfterCaptcha,
  startCitation,
} from "@/lib/api";

const INITIAL_NAP: NapData = {
  url: "",
  country: "Pakistan",
  name: "",
  address: "",
  phone: "",
  email: "",
  category: "",
  description: "",
  hours: "Mon-Sat: 9:00 AM - 6:00 PM",
};

const INITIAL_STATUS: AgentStatus = {
  is_running: false,
  business_id: null,
  progress: 0,
  total_sites: 15,
  completed_sites: 0,
  success_count: 0,
  pending_count: 15,
  failed_count: 0,
  current_site: "",
  requires_captcha: false,
  captcha_message: "",
  logs: ["System ready. Enter a website URL and click 'Start Agent'."],
};

export default function DashboardPage() {
  const [url, setUrl] = useState("");
  const [country, setCountry] = useState("Pakistan");
  const [nap, setNap] = useState<NapData>(INITIAL_NAP);
  const [status, setStatus] = useState<AgentStatus>(INITIAL_STATUS);
  const [citations, setCitations] = useState<CitationItem[]>([]);
  const [isExtracting, setIsExtracting] = useState(false);
  const [hasExtracted, setHasExtracted] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const s = await getStatus();
        setStatus(s);
        if (s.business_id) {
          const report = await getReport(s.business_id);
          setCitations(report);
        }
      } catch {
        // Ignore transient polling errors when local backend isn't started yet
      }
    }, 2000);

    return () => clearInterval(interval);
  }, []);

  const handleStartAgent = async () => {
    if (!url.trim()) {
      setError("Please enter a valid website URL (e.g. https://example.com).");
      return;
    }
    setError("");
    setIsExtracting(true);

    try {
      const extracted = await extractNap(url.trim(), country);
      setNap(extracted);
      setHasExtracted(true);
      await startCitation(extracted);
      const report = await getReport(extracted.business_id);
      setCitations(report);
    } catch (err: unknown) {
      setError(
        err instanceof Error
          ? err.message
          : "Backend connection failed. Make sure uvicorn is running on port 8000."
      );
    } finally {
      setIsExtracting(false);
    }
  };

  const handleManualSubmit = async () => {
    setError("");
    try {
      const res = await startCitation({ ...nap, url: url || nap.url, country });
      const report = await getReport(res.business_id);
      setCitations(report);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to start citations.");
    }
  };

  const handleCaptchaDone = async () => {
    try {
      await resumeAfterCaptcha();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not resume agent.");
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-navy-900 text-white shadow-md">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-white/10 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5 text-sky-300" />
            </div>
            <span className="text-lg font-bold tracking-tight">
              CitationPro <span className="font-normal text-sky-200">- Local SEO Agent</span>
            </span>
          </div>
          <div className="flex items-center gap-2 text-xs text-sky-100 bg-white/10 px-3 py-1.5 rounded-full">
            <span
              className={`w-2 h-2 rounded-full ${
                status.is_running ? "bg-amber-400 animate-pulse" : "bg-emerald-400"
              }`}
            />
            {status.is_running ? "Agent Active" : "Ready"}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8 space-y-6">
        <section className="bg-navy-900 text-white rounded-2xl p-8 shadow-lg">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-1.5 text-xs font-medium bg-white/10 text-sky-200 px-3 py-1 rounded-full mb-4">
              <Sparkles className="w-3.5 h-3.5" /> AI-Powered Local SEO Automation
            </div>
            <h1 className="text-2xl md:text-3xl font-bold mb-2">
              Build High-Authority Local Citations Automatically
            </h1>
            <p className="text-sm text-slate-300 mb-6">
              Enter a client website URL. Our LangGraph + Gemini agent extracts NAP details, saves them to SQLite, and submits to 15 targeted directories via Playwright.
            </p>
          </div>

          <div className="flex flex-col md:flex-row gap-3">
            <div className="relative flex-1">
              <Globe className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://falconpackers.com"
                className="w-full pl-10 pr-4 py-3 rounded-xl bg-white text-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-sky-400"
              />
            </div>

            <select
              value={country}
              onChange={(e) => setCountry(e.target.value)}
              className="px-4 py-3 rounded-xl bg-white text-slate-900 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-sky-400"
            >
              <option value="Pakistan">Pakistan</option>
              <option value="USA">USA</option>
              <option value="UK">UK</option>
            </select>

            <button
              onClick={handleStartAgent}
              disabled={isExtracting || status.is_running}
              className="px-6 py-3 rounded-xl bg-sky-500 hover:bg-sky-400 disabled:bg-slate-500 text-navy-900 font-bold text-sm transition shadow-sm whitespace-nowrap"
            >
              {isExtracting ? "Extracting NAP..." : "Start Agent"}
            </button>
          </div>

          {error && (
            <div className="mt-4 text-xs bg-rose-500/20 border border-rose-400/40 text-rose-100 px-4 py-2.5 rounded-lg">
              {error}
            </div>
          )}
        </section>

        {status.requires_captcha && (
          <div className="bg-amber-50 border border-amber-300 rounded-xl p-5 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-sm">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-6 h-6 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <h3 className="font-bold text-amber-900 text-sm">
                  Captcha Complete Karo
                </h3>
                <p className="text-xs text-amber-800 mt-0.5">
                  {status.captcha_message ||
                    `Manual verification required on ${status.current_site}. Complete it in the opened browser window and click Resume.`}
                </p>
              </div>
            </div>
            <button
              onClick={handleCaptchaDone}
              className="bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold px-4 py-2 rounded-lg transition shrink-0"
            >
              Captcha Done - Resume
            </button>
          </div>
        )}

        <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <p className="text-xs font-semibold text-slate-500 uppercase">Total Sites</p>
            <div className="mt-2 flex items-center justify-between">
              <span className="text-3xl font-bold text-navy-900">{status.total_sites}</span>
              <Globe className="w-6 h-6 text-navy-700 opacity-70" />
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <p className="text-xs font-semibold text-slate-500 uppercase">Success</p>
            <div className="mt-2 flex items-center justify-between">
              <span className="text-3xl font-bold text-emerald-600">{status.success_count}</span>
              <CheckCircle2 className="w-6 h-6 text-emerald-600 opacity-70" />
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <p className="text-xs font-semibold text-slate-500 uppercase">Pending</p>
            <div className="mt-2 flex items-center justify-between">
              <span className="text-3xl font-bold text-amber-500">{status.pending_count}</span>
              <Clock className="w-6 h-6 text-amber-500 opacity-70" />
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <p className="text-xs font-semibold text-slate-500 uppercase">Failed</p>
            <div className="mt-2 flex items-center justify-between">
              <span className="text-3xl font-bold text-rose-600">{status.failed_count}</span>
              <XCircle className="w-6 h-6 text-rose-600 opacity-70" />
            </div>
          </div>
        </section>

        <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-navy-900">Agent Progress</h2>
              <p className="text-xs text-slate-500">
                {status.current_site
                  ? `Processing: ${status.current_site}`
                  : "Waiting for task..."}
              </p>
            </div>
            <span className="text-sm font-bold text-navy-900">{status.progress}%</span>
          </div>

          <div className="w-full h-3 bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-navy-900 transition-all duration-500"
              style={{ width: `${status.progress}%` }}
            />
          </div>

          <div className="bg-navy-900 text-slate-200 rounded-xl p-4 font-mono text-xs h-44 overflow-y-auto space-y-1.5">
            <div className="flex items-center gap-1.5 text-sky-300 font-semibold pb-1 border-b border-white/10">
              <Terminal className="w-3.5 h-3.5" /> Live Agent Logs
            </div>
            {status.logs.map((log, i) => (
              <div key={i} className="leading-relaxed">
                <span className="text-slate-500 mr-2">&gt;</span>
                {log}
              </div>
            ))}
          </div>
        </section>

        <NapForm
          nap={nap}
          onChange={setNap}
          onStartCitations={handleManualSubmit}
          isRunning={status.is_running}
          hasExtracted={hasExtracted}
        />

        <CitationTable citations={citations} />
      </main>
    </div>
  );
}
