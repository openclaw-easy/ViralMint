// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2025-2026 ViralMint Contributors
import { describe, expect, it } from "vitest"
import { videoFileStem } from "./downloadVideo"

describe("videoFileStem", () => {
  it("keeps a title's words in any language (the old rule kept A-Z only)", () => {
    expect(videoFileStem("信仰是什么？")).toBe("信仰是什么？")
    expect(videoFileStem("What is Faith? - Bishop || Youth")).toBe("What is Faith_ - Bishop _ Youth")
    expect(videoFileStem("Plain title")).toBe("Plain title")
  })
  it("never returns a name a file system refuses", () => {
    for (const t of ['a/b\\c:d*e?f"g<h>i|j', "ends with dots...", "tab\tnew\nline", "x".repeat(300)]) {
      const stem = videoFileStem(t)
      expect(stem).not.toMatch(/[<>:"/\\|?*\x00-\x1f]/)   // eslint-disable-line no-control-regex
      expect(stem).not.toMatch(/[ .]$/)
      expect(stem.length).toBeLessThanOrEqual(80)
    }
    expect(videoFileStem("???")).toBe("video")
    expect(videoFileStem("")).toBe("video")
    expect(videoFileStem(null)).toBe("video")
  })
})
