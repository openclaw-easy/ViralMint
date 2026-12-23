import { afterEach, describe, expect, it, vi } from "vitest"
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react"
import http from "../../api/http"
import AIProviderSection from "./AIProviderSection"

vi.mock("../../api/http", () => ({ default: { get: vi.fn() } }))

const REGISTRY = {
  anthropic: { default_model: "claude-sonnet-5-6", models: ["claude-haiku-5-5", "claude-sonnet-5-6"] },
  openai: { default_model: "gpt-6.1-terra", models: ["gpt-6.1-terra"] },
}

async function openForm(settings) {
  http.get.mockResolvedValue({ data: { value: REGISTRY } })
  const updateSettings = vi.fn().mockResolvedValue({})
  render(<AIProviderSection settings={{ ai_api_key_set: true, ...settings }} updateSettings={updateSettings} />)
  fireEvent.click(await screen.findByRole("button", { name: "Update" }))
  return updateSettings
}
const modelBox = () => screen.getAllByRole("combobox")[1]
async function options() {
  fireEvent.mouseDown(modelBox())
  return within(await screen.findByRole("listbox")).getAllByRole("option").map((o) => o.textContent)
}

afterEach(cleanup)

describe("the model list", () => {
  it("keeps a saved model that is no longer listed, selected, and saves it unchanged", async () => {
    const updateSettings = await openForm({ ai_provider: "anthropic", ai_model: "claude-opus-4-7" })
    expect(modelBox().textContent).toBe("claude-opus-4-7")
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    expect(updateSettings).toHaveBeenCalledWith({ ai_provider: "anthropic", ai_model: "claude-opus-4-7" })
  })

  it("adds nothing when the saved model is listed", async () => {
    await openForm({ ai_provider: "anthropic", ai_model: "claude-haiku-5-5" })
    expect(await options()).toHaveLength(2)
  })

  it("does not carry the saved model over to another provider", async () => {
    await openForm({ ai_provider: "anthropic", ai_model: "claude-opus-4-7" })
    fireEvent.mouseDown(screen.getAllByRole("combobox")[0])
    fireEvent.click(await screen.findByRole("option", { name: "OpenAI (GPT)" }))
    expect(modelBox().textContent).toContain("gpt-6.1-terra")
    expect(await options()).toHaveLength(1)
  })
})
