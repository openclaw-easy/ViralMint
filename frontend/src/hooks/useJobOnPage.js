// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2025-2026 ViralMint Contributors
import { useLayoutEffect } from "react"

// The jobs whose outcome the page on screen shows itself. useWebSocket reads this when a job fails: the page says
// why (a tool page's error alert with Try again), so a toast would say it twice. Anywhere else the toast is the only
// notice. Counted, not a set: two mounted components may follow one job.
const onPage = new Map()
export const isJobOnPage = (jobId) => onPage.has(jobId)

/** Mark `jobId` as shown by this page while it is mounted. */
export default function useJobOnPage(jobId) {
  // Layout, not passive: a job can fail within milliseconds of its submit answer.
  useLayoutEffect(() => {
    if (!jobId) return undefined
    onPage.set(jobId, (onPage.get(jobId) || 0) + 1)
    return () => {
      const left = onPage.get(jobId) - 1
      if (left > 0) onPage.set(jobId, left)
      else onPage.delete(jobId)
    }
  }, [jobId])
}
