import React from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, Newspaper } from "lucide-react";
import { api } from "../../services/api";
import { LoadingPanel, NoticeBanner, SectionHeader } from "../../components/MetricCard";

export const NewsView: React.FC = () => {
  const q = useQuery({ queryKey: ["bulletins"], queryFn: () => api.getBulletins() });

  if (q.isLoading) return <LoadingPanel label="Loading official bulletin directory..." />;

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Official Weather Bulletins & Source Directory"
        subtitle="Verified Indian meteorological agency portals — strictly separated from live official warnings"
      />

      <NoticeBanner variant="info" title="Transparent Feed Policy">
        {q.data?.note} RAINCAST does not scrape untrusted news websites or fabricate headlines.
      </NoticeBanner>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {(q.data?.items || []).map((b) => (
          <a
            key={b.id}
            href={b.source_url}
            target="_blank"
            rel="noreferrer"
            className="panel p-5 hover:border-sky-500/60 transition-colors flex flex-col justify-between gap-3"
          >
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-[10px] font-mono uppercase text-sky-400">
                  <Newspaper className="h-3.5 w-3.5" /> {b.category}
                </span>
                <span className="text-[10px] font-mono text-slate-400">{b.region}</span>
              </div>
              <h3 className="text-sm font-semibold text-slate-100">{b.headline}</h3>
              <p className="text-xs text-slate-300 leading-relaxed">{b.summary}</p>
            </div>
            <div className="pt-3 border-t border-navy-800 flex items-center justify-between text-[11px]">
              <span className="text-slate-400">{b.agency}</span>
              <span className="text-sky-400 inline-flex items-center gap-1 font-medium">
                Open Official Portal <ExternalLink className="h-3 w-3" />
              </span>
            </div>
          </a>
        ))}
      </div>
    </div>
  );
};
