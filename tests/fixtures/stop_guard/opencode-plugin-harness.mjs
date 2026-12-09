// Runs the OpenCode stop-guard plugin against a stand-in for OpenCode's plugin context and prints what it did.
// Usage: node opencode-plugin-harness.mjs <plugin.mjs> <directory> <steps.json>
// Each step is {"idle": <experimental.idle hook event>}, {"person_prompt": "<sessionID>"} (a person's or a parent's
// prompt), {"child": {"sessionID": …, "parentID": …}} (a subagent's session is created), or {"compaction": "<sessionID>"}
// (the session is compacted: OpenCode keeps its ID and runs the `compaction` hook, if the plugin registered one).
import { readFileSync } from "node:fs"
import { pathToFileURL } from "node:url"

const [pluginPath, directory, stepsPath] = process.argv.slice(2)
const steps = JSON.parse(readFileSync(stepsPath, "utf8"))
const seen = { hooks: [], synthetic: [], compactions: 0 }
const hooks = {}
const parents = {}

const ctx = {
  location: { directory },
  session: {
    hook: async (name, callback) => {
      seen.hooks.push(name)
      hooks[name] = callback
      return { dispose: async () => {} }
    },
    get: async ({ sessionID }) => ({ id: sessionID, parentID: parents[sessionID] }),
    // OpenCode runs no prompt hook for a synthetic message.
    synthetic: async ({ sessionID, text, metadata }) => {
      seen.synthetic.push({ sessionID, text, metadata })
      return {}
    },
  },
}

const plugin = (await import(pathToFileURL(pluginPath).href)).default
await plugin.setup(ctx)
for (const step of steps) {
  if ("person_prompt" in step) await hooks.prompt?.({ sessionID: step.person_prompt })
  else if ("child" in step) parents[step.child.sessionID] = step.child.parentID
  else if ("compaction" in step) {
    seen.compactions += 1
    if (hooks.compaction) await hooks.compaction({ sessionID: step.compaction })
  } else await hooks["experimental.idle"]?.(step.idle) // a plugin that registered nothing ignores it
}
seen.id = plugin.id
console.log(JSON.stringify(seen))
