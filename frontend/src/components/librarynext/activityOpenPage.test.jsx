// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2025-2026 ViralMint Contributors
//
// Activity's failed row offers "Open <page>" for the page that runs the job. It used to show a
// "Retry" button whose only action was a toast callback the layout never passed, so the click did
// nothing at all. Every route pageForJob returns must exist in App.jsx, for every job type the
// backend creates.
import { describe, it, expect, vi } from "vitest"
import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import path from "node:path"
import { render, screen, fireEvent } from "@testing-library/react"
import { PRODUCERS, JOB_ONLY_LABELS, pageForJob, activityFromJob } from "./assetModel"
import ActivityPanel from "./ActivityPanel"

const here = path.dirname(fileURLToPath(import.meta.url))
const appSrc = readFileSync(path.join(here, "../../App.jsx"), "utf8")
const ROUTES = [...appSrc.matchAll(/path="([^"]+)"/g)].map((m) => m[1]).filter((p) => p !== "*")

function routeExists(to) {
  const parts = to.split("?")[0].replace(/^\//, "").split("/")
  return ROUTES.some((route) => {
    const r = route.replace(/^\//, "").split("/")
    return r.length === parts.length && r.every((seg, i) => seg.startsWith(":") || seg === parts[i])
  })
}

// Every job type backend/ creates (create_job("<type>", …)); the tool: ones come from the taxonomy.
const BACKEND_JOB_TYPES = [
  "generate", "download", "news_scout", "analyze", "upload", "studio_voice", "scout", "studio_plan",
  "news_save", "motion_render", "motion_compose", "batch_generate",
  "studio_audio",   // created through studio_audio.JOB_TYPE, not a literal
]
const TOOL_TYPES = [...Object.keys(PRODUCERS), ...Object.keys(JOB_ONLY_LABELS)].filter((k) => k.startsWith("tool:"))

describe("pageForJob", () => {
  it("names a route App.jsx has, for every job type", () => {
    const inputs = [null, { type: "clip_extraction" }, { project_id: "p1" }, { downloaded_video_id: "d1" },
      { video_ids: ["v1"] }, { generated_video_id: "g1" }, { type: "channel_analysis" }]
    for (const job_type of [...BACKEND_JOB_TYPES, ...TOOL_TYPES]) {
      for (const input of inputs) {
        const page = pageForJob({ job_type, input_json: input ? JSON.stringify(input) : null })
        if (page) expect(routeExists(page.to), `${job_type} → ${page.to}`).toBe(true)
      }
    }
  })

  it("opens a tool page as a tool, the Clipper for a cut, the project for a Studio render", () => {
    expect(pageForJob({ job_type: "tool:remove_silence" })).toEqual({ to: "/tools/remove-silence", name: "tool" })
    expect(pageForJob({ job_type: "tool:subtitle_export" })).toEqual({ to: "/tools/subtitles", name: "tool" })
    expect(pageForJob({ job_type: "generate", input_json: '{"type":"clip_extraction"}' }).name).toBe("Clipper")
    expect(pageForJob({ job_type: "generate", input_json: '{"project_id":"abc"}' }))
      .toEqual({ to: "/stock/p/abc", name: "Video Studio" })
    expect(pageForJob({ job_type: "analyze", input_json: '{"video_ids":["v9"]}' }).to).toBe("/videos?open=dl%3Av9")
    expect(pageForJob({ job_type: "tool:no_such_tool" })).toBeNull()
    expect(pageForJob({ job_type: "something_else" })).toBeNull()
  })

  it("opens the uploaded video, and Chat for a channel analysis (asked for there)", () => {
    expect(pageForJob({ job_type: "upload", input_json: '{"generated_video_id":"g7","platforms":["youtube"]}' }))
      .toEqual({ to: "/videos?open=gv%3Ag7", name: "Library" })
    expect(pageForJob({ job_type: "analyze", input_json: '{"url":"https://youtube.com/@x","type":"channel_analysis"}' }))
      .toEqual({ to: "/", name: "Chat" })
  })
})

describe("ActivityPanel's failed row", () => {
  it("opens the page that runs the job", () => {
    const onOpenPage = vi.fn()
    const job = activityFromJob({ id: "j1", job_type: "tool:trim", status: "failed", error_message: "boom",
      created_at: "2026-12-07T10:00:00" })
    render(<ActivityPanel open jobs={[job]} total={1} onClose={() => {}} onOpenPage={onOpenPage} />)
    fireEvent.click(screen.getByRole("button", { name: /Open tool/ }))
    expect(onOpenPage).toHaveBeenCalledWith("/tools/trim")
    expect(screen.queryByRole("button", { name: /^Retry$/ })).toBeNull()
  })

  it("offers no button when no page starts the job again", () => {
    const job = activityFromJob({ id: "j2", job_type: "mystery", status: "failed", created_at: "2026-12-07T10:00:00" })
    render(<ActivityPanel open jobs={[job]} total={1} onClose={() => {}} onOpenPage={() => {}} />)
    expect(screen.queryByRole("button", { name: /^Open / })).toBeNull()
  })
})
