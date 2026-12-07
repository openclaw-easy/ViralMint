// SPDX-License-Identifier: AGPL-3.0-only
// Copyright (c) 2025-2026 ViralMint Contributors
// Save a generated video (same-origin stream) as a file. A link with
// `download` saves instead of opening a playing tab — the one implementation
// for the Library detail and the Studio's finished-video card.

// A download's file name from a title. The same rule as the backend's `clip_file_stem`: only the characters a
// file system refuses are replaced, so a title in any language keeps its words (the old rule kept A-Z and
// digits only, and a Chinese or Arabic title was saved as "______.mp4").
// eslint-disable-next-line no-control-regex
const UNSAFE_NAME_CHARS = /[<>:"/\\|?*\x00-\x1f]/g
export const videoFileStem = (title) => {
  const stem = String(title || "").replace(UNSAFE_NAME_CHARS, "_").replace(/\s+/g, " ").replace(/_{2,}/g, "_")
    .trim().slice(0, 80).replace(/[ ._]+$/, "")
  return stem.replace(/_/g, "") ? stem : "video"
}
export const videoFileName = (title) => `${videoFileStem(title)}.mp4`

export function downloadGeneratedVideo(video) {
  if (!video?.id) return
  const a = document.createElement("a")
  a.href = `/api/videos/${video.id}/stream`
  a.download = videoFileName(video.title)
  a.click()
}
