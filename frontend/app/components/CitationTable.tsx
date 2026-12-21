"use client";

import { CitationItem } from "@/lib/api";
import { ExternalLink, CheckCircle2, Clock, XCircle, AlertTriangle } from "lucide-react";

interface CitationTableProps {
  citations: CitationItem[];
}

export default function CitationTable({ citations }: CitationTableProps) {
  const renderBadge = (status: CitationItem["status"]) => {
    switch (status) {
      case "Success":
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
            <CheckCircle2 className="w-3.5 h-3.5" /> Success
          </span>
        );
      case "Failed":
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-rose-50 text-rose-700 border border-rose-200">
            <XCircle className="w-3.5 h-3.5" /> Failed
          </span>
        );
      case "Action Required":
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-700 border border-amber-200">
            <AlertTriangle className="w-3.5 h-3.5" /> Captcha Needed
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-600 border border-slate-200">
            <Clock className="w-3.5 h-3.5" /> Pending
          </span>
        );
    }
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-navy-900">Citation Report</h2>
          <p className="text-xs text-slate-500">
            Live directory submission status & generated listing URLs
          </p>
        </div>
        <span className="text-xs font-semibold text-navy-700 bg-slate-100 px-3 py-1 rounded-full">
          {citations.length} Directories
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500 border-b border-slate-200">
              <th className="px-6 py-3">Site Name</th>
              <th className="px-6 py-3">Status</th>
              <th className="px-6 py-3">Link</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-sm">
            {citations.length === 0 ? (
              <tr>
                <td colSpan={3} className="px-6 py-10 text-center text-slate-400">
                  No citations yet. Enter a website URL and click &quot;Start Agent&quot; to begin.
                </td>
              </tr>
            ) : (
              citations.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50/80 transition">
                  <td className="px-6 py-3.5 font-medium text-navy-900">
                    {item.site_name}
                    {item.note && (
                      <p className="text-xs font-normal text-slate-400 mt-0.5">{item.note}</p>
                    )}
                  </td>
                  <td className="px-6 py-3.5">{renderBadge(item.status)}</td>
                  <td className="px-6 py-3.5">
                    {item.listing_url ? (
                      <a
                        href={item.listing_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-navy-700 hover:underline font-medium text-xs"
                      >
                        View Listing <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    ) : (
                      <a
                        href={item.site_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 text-slate-400 hover:text-navy-700 text-xs"
                      >
                        Directory <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
