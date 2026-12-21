
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "";
export interface NapData {
  business_id?: number;
  url: string;
  country: string;
  name: string;
  address: string;
  phone: string;
  email: string;
  category: string;
  description: string;
  hours: string;
}

export interface CitationItem {
  id: number;
  site_name: string;
  site_url: string;
  country: string;
  status: "Pending" | "Success" | "Failed" | "Action Required";
  listing_url: string;
  note?: string;
}

export interface AgentStatus {
  is_running: boolean;
  business_id: number | null;
  progress: number;
  total_sites: number;
  completed_sites: number;
  success_count: number;
  pending_count: number;
  failed_count: number;
  current_site: string;
  requires_captcha: boolean;
  captcha_message: string;
  logs: string[];
}

async function handleResponse<T>(res: Response): Promise<T> {
  const text = await res.text();
  if (!res.ok) {
    throw new Error(`API error (${res.status})`);
  }
  try {
    return JSON.parse(text) as T;
  } catch {
    throw new Error("Server returned invalid response");
  }
}

export async function extractNap(url: string, country: string): Promise<NapData> {
  const res = await fetch(`${API_BASE_URL}/extract-nap`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, country }),
  });
  return handleResponse<NapData>(res);
}

export async function startCitation(nap: NapData): Promise<{ message: string; business_id: number }> {
  const res = await fetch(`${API_BASE_URL}/start-citation`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(nap),
  });
  return handleResponse<{ message: string; business_id: number }>(res);
}

export async function resumeAfterCaptcha(): Promise<{ message: string }> {
  const res = await fetch(`${API_BASE_URL}/resume-captcha`, {
    method: "POST",
  });
  return handleResponse<{ message: string }>(res);
}

export async function getStatus(): Promise<AgentStatus> {
  const res = await fetch(`${API_BASE_URL}/status`, { cache: "no-store" });
  return handleResponse<AgentStatus>(res);
}

export async function getReport(businessId?: number | null): Promise<CitationItem[]> {
  const query = businessId ? `?business_id=${businessId}` : "";
  const res = await fetch(`${API_BASE_URL}/report${query}`, { cache: "no-store" });
  return handleResponse<CitationItem[]>(res);
}
