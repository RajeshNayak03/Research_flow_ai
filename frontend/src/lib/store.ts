"use client";
import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { ModeId } from "./mock-data";
import type { ChatResult } from "./api";

export type Theme = "light" | "dark" | "system";
export type TextSize = "sm" | "md" | "lg";

export interface ResearchFilters {
  dateFrom: string; dateTo: string; region: string; preferred: string; excluded: string;
  level: string; language: string; length: string; citationStyle: string; sourceScope: string;
}

export interface Session {
  id: string; question: string; mode: ModeId; projectId: string; createdAt: string;
  status: "planning" | "running" | "completed" | "cancelled" | "failed";
  plan: string[]; filters: ResearchFilters; attachments: string[]; urls: string[];
  /** Last scripted event applied — like SSE Last-Event-ID, so a run resumes after navigating away. */
  lastEventId?: number;
  feedback?: "up" | "down";
  /** Real answer from POST /chat (quick and document modes). */
  result?: ChatResult;
  error?: string;
}

export interface SavedReport { html: string; savedAt: string; versions: { at: string; html: string }[] }

interface State {
  theme: Theme; textSize: TextSize; reduceMotion: boolean; sidebarCollapsed: boolean; signedIn: boolean;
  sessions: Session[];
  reports: Record<string, SavedReport>;
  deletedProjects: string[];
  set: (p: Partial<Pick<State, "theme" | "textSize" | "reduceMotion" | "sidebarCollapsed" | "signedIn">>) => void;
  addSession: (s: Session) => void;
  updateSession: (id: string, p: Partial<Session>) => void;
  saveReport: (id: string, html: string, snapshot?: boolean) => void;
  deleteProject: (id: string) => void;
}

export const useApp = create<State>()(
  persist(
    (set) => ({
      theme: "system", textSize: "md", reduceMotion: false, sidebarCollapsed: false, signedIn: false,
      sessions: [], reports: {}, deletedProjects: [],
      set: (p) => set(p),
      addSession: (s) => set((st) => ({ sessions: [s, ...st.sessions] })),
      updateSession: (id, p) => set((st) => ({ sessions: st.sessions.map((s) => (s.id === id ? { ...s, ...p } : s)) })),
      saveReport: (id, html, snapshot) => set((st) => {
        const cur = st.reports[id];
        const at = new Date().toISOString();
        const versions = snapshot ? [{ at, html }, ...(cur?.versions ?? [])].slice(0, 20) : cur?.versions ?? [];
        return { reports: { ...st.reports, [id]: { html, savedAt: at, versions } } };
      }),
      deleteProject: (id) => set((st) => ({ deletedProjects: [...st.deletedProjects, id], sessions: st.sessions.filter((s) => s.projectId !== id) })),
    }),
    { name: "researchflow-ui" },
  ),
);
