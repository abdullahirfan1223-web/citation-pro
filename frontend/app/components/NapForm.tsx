"use client";

import { NapData } from "@/lib/api";
import { Building2, Mail, MapPin, Phone, Tag, Clock, FileText, Play } from "lucide-react";

interface NapFormProps {
  nap: NapData;
  onChange: (updated: NapData) => void;
  onStartCitations: () => void;
  isRunning: boolean;
  hasExtracted: boolean;
}

export default function NapForm({
  nap,
  onChange,
  onStartCitations,
  isRunning,
  hasExtracted,
}: NapFormProps) {
  const updateField = (field: keyof NapData, value: string) => {
    onChange({ ...nap, [field]: value });
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
      <div className="flex items-center justify-between mb-5 pb-3 border-b border-slate-100">
        <div>
          <h2 className="text-lg font-semibold text-navy-900">
            Business NAP Details
          </h2>
          <p className="text-xs text-slate-500">
            Review or edit extracted details before submitting to citation directories.
          </p>
        </div>
        {hasExtracted && (
          <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
            Saved to DB
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-1.5">
            <Building2 className="w-3.5 h-3.5 text-navy-700" /> Business Name
          </label>
          <input
            type="text"
            value={nap.name}
            onChange={(e) => updateField("name", e.target.value)}
            placeholder="e.g. Falcon Packers"
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
          />
        </div>

        <div>
          <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-1.5">
            <Phone className="w-3.5 h-3.5 text-navy-700" /> Phone Number
          </label>
          <input
            type="text"
            value={nap.phone}
            onChange={(e) => updateField("phone", e.target.value)}
            placeholder="+92 300 1234567"
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
          />
        </div>

        <div>
          <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-1.5">
            <Mail className="w-3.5 h-3.5 text-navy-700" /> Business Email
          </label>
          <input
            type="email"
            value={nap.email}
            onChange={(e) => updateField("email", e.target.value)}
            placeholder="info@company.com"
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
          />
        </div>

        <div>
          <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-1.5">
            <Tag className="w-3.5 h-3.5 text-navy-700" /> Category
          </label>
          <input
            type="text"
            value={nap.category}
            onChange={(e) => updateField("category", e.target.value)}
            placeholder="Custom Packaging Manufacturer"
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
          />
        </div>

        <div className="md:col-span-2">
          <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-1.5">
            <MapPin className="w-3.5 h-3.5 text-navy-700" /> Full Address
          </label>
          <input
            type="text"
            value={nap.address}
            onChange={(e) => updateField("address", e.target.value)}
            placeholder="Street, City, State/Province, Zip Code"
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
          />
        </div>

        <div className="md:col-span-2">
          <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-1.5">
            <Clock className="w-3.5 h-3.5 text-navy-700" /> Business Hours
          </label>
          <input
            type="text"
            value={nap.hours}
            onChange={(e) => updateField("hours", e.target.value)}
            placeholder="Mon-Sat: 9:00 AM - 6:00 PM"
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
          />
        </div>

        <div className="md:col-span-2">
          <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 mb-1.5">
            <FileText className="w-3.5 h-3.5 text-navy-700" /> Business Description
          </label>
          <textarea
            rows={3}
            value={nap.description}
            onChange={(e) => updateField("description", e.target.value)}
            placeholder="Short SEO-friendly description of the business..."
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
          />
        </div>
      </div>

      <div className="mt-5 flex justify-end">
        <button
          onClick={onStartCitations}
          disabled={isRunning || !nap.name}
          className="inline-flex items-center gap-2 bg-navy-900 hover:bg-navy-800 disabled:bg-slate-400 text-white text-sm font-semibold px-5 py-2.5 rounded-lg transition shadow-sm"
        >
          <Play className="w-4 h-4" />
          {isRunning ? "Agent Running..." : "Submit to 15 Citation Sites"}
        </button>
      </div>
    </div>
  );
}
