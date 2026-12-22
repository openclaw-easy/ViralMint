// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2025-2026 ViralMint Contributors
/**
 * A failed job is said once: by the tool page on screen that follows it (its alert, with Try again), or by a toast
 * when no page does. Every tool page used to say it twice, its own alert and the toast.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { act, cleanup, render, renderHook } from "@testing-library/react"
import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import path from "node:path"

const handlers = vi.hoisted(() => ({}))
vi.mock("../api/websocket", () => ({
  ws: {
    on: (type, fn) => { handlers[type] = fn; return () => { delete handlers[type] } },
    connect: () => {}, disconnect: () => {}, updateAuthToken: () => {}, send: () => {},
  },
}))
vi.mock("../api/http", () => ({ default: { get: vi.fn(() => Promise.resolve({ data: {} })), post: vi.fn() } }))

import useWebSocket from "./useWebSocket"
import useJobOnPage, { isJobOnPage } from "./useJobOnPage"
import useAppStore from "../store/appStore"

function Page({ jobId }) {
  useJobOnPage(jobId)
  return null
}

let showSnackbar
beforeEach(() => {
  showSnackbar = vi.fn()
  useAppStore.setState({ showSnackbar, messages: [], activeJobs: { j1: { jobType: "tool:trim", status: "running" } } })
  renderHook(() => useWebSocket())
})
afterEach(cleanup)

const fail = () => act(() => { handlers.job_failed({ job_id: "j1", job_type: "tool:trim", error: "ffmpeg said no" }) })

describe("a failed job is said once", () => {
  it("by the page that follows it: no toast, the chat still records it", () => {
    render(<Page jobId="j1" />)
    fail()
    expect(showSnackbar).not.toHaveBeenCalled()
    expect(useAppStore.getState().activeJobs.j1.status).toBe("failed")
    expect(useAppStore.getState().messages.at(-1).content).toContain("ffmpeg said no")
  })

  it("by a toast when no page follows it", () => {
    fail()
    expect(showSnackbar).toHaveBeenCalledWith("ffmpeg said no", "error")
  })

  it("by a toast once the page that followed it is gone", () => {
    const { unmount } = render(<Page jobId="j1" />)
    unmount()
    expect(isJobOnPage("j1")).toBe(false)
    fail()
    expect(showSnackbar).toHaveBeenCalledWith("ffmpeg said no", "error")
  })

  it("is counted: one of two followers leaving keeps the job on the page", () => {
    const a = render(<Page jobId="j1" />)
    render(<Page jobId="j1" />)
    a.unmount()
    expect(isJobOnPage("j1")).toBe(true)
  })

  it("is wired into ToolRunner, which shows the failure alert", () => {
    const src = readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), "../components/tools/ToolRunner.jsx"), "utf8")
    expect(src).toMatch(/useJobOnPage\(jobId\)/)
  })
})
