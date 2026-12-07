// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2025-2026 ViralMint Contributors
// What the Library says after a delete that left a file on disk.
import { describe, expect, it } from "vitest"
import { leftBehindCount, leftBehindNote } from "./assetModel"

describe("leftBehindNote", () => {
  it("is the server's sentence when a file stayed on disk, and nothing otherwise", () => {
    const said = "Removed from your Library. A file was in use and is still on disk: clip.mp4"
    expect(leftBehindNote({ ok: true, message: said, left_behind: ["clip.mp4"] })).toBe(said)
    expect(leftBehindNote({ ok: true, message: "Deleted" })).toBeNull()
    expect(leftBehindNote({ ok: true, message: "Deleted", left_behind: [] })).toBeNull()
    expect(leftBehindNote({ left_behind: ["x"], message: 7 })).toBeNull()
    expect(leftBehindNote(undefined)).toBeNull()
    expect(leftBehindNote("Deleted")).toBeNull()
  })
})

describe("leftBehindCount", () => {
  it("is the number of files an answer names, and zero for an answer that names none", () => {
    expect(leftBehindCount({ ok: true, deleted: 4, left_behind: ["a.mp4", "b.jpg"] })).toBe(2)
    expect(leftBehindCount({ ok: true, deleted: 4 })).toBe(0)
    expect(leftBehindCount({ left_behind: [] })).toBe(0)
    expect(leftBehindCount({ left_behind: "a.mp4" })).toBe(0)
    expect(leftBehindCount(undefined)).toBe(0)
  })
})
