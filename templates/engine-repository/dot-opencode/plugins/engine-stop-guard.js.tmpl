// The kernel's stop guard for OpenCode (kernel: guideline:harness-support § Stop Guard).
//
// OpenCode runs the `experimental.idle` session hook when a session has finished its model work and would go idle;
// input the hook admits, such as a synthetic message, continues the same execution instead (OpenCode v2.4.4 source:
// packages/plugin/src/promise/session.ts § SessionIdle). A subagent is a child session with its own ID, so the same
// hook guards it; it is held only to the work it started (`decide --subagent`). The decision itself, the loop guard
// included, is `engine-stop-guard decide`; this file only carries it to and from OpenCode. As it loads, it runs
// `engine-harness install --harness opencode`, which installs what OpenCode needs here, this file's newer version
// included (it takes effect at the next start). In a repository whose environment has no kernel providing these
// commands, a workspace or one pinned to a kernel that predates them, it does nothing.
import { execFile } from "node:child_process"
import { readFileSync } from "node:fs"
import { join } from "node:path"

const UV = ["run", "--quiet", "--frozen"]
const DECIDE = UV.concat(["engine-stop-guard", "decide", "--json"])
const INSTALL = UV.concat(["engine-harness", "install", "--harness", "opencode", "--quiet"])
const KERNEL_IN_LOCKFILE = 'name = "convergence-engine-kernel"' // the kernel's own lockfile and every engine's name it
const UV_COMMAND_MISSING = "Failed to spawn" // uv's report that the locked environment has no such command
const TIMEOUT_MILLISECONDS = 60000

function uv(directory, args) {
  return new Promise((resolve) => {
    execFile("uv", args, { cwd: directory, timeout: TIMEOUT_MILLISECONDS }, (error, stdout, stderr) => {
      if (error) {
        if (!String(stderr).includes(UV_COMMAND_MISSING)) console.error("engine-stop-guard: " + (stderr || error.message))
        resolve(null)
        return
      }
      resolve(stdout)
    })
  })
}

async function decide(directory, sessionID, continuing, subagent) {
  const args = DECIDE.concat(["--session-id", sessionID], continuing ? ["--continuing"] : [], subagent ? ["--subagent"] : [])
  const stdout = await uv(directory, args)
  if (stdout === null) return null
  try {
    return JSON.parse(stdout)
  } catch (parseError) {
    console.error("engine-stop-guard: the verdict is not JSON: " + parseError.message)
    return null
  }
}

function lockfileNamesTheKernel(directory) {
  try {
    return readFileSync(join(directory, "uv.lock"), "utf8").includes(KERNEL_IN_LOCKFILE)
  } catch (error) {
    return false
  }
}

export default {
  id: "engine-stop-guard",
  async setup(ctx) {
    const directory = ctx.location.directory
    if (!lockfileNamesTheKernel(directory)) return
    uv(directory, INSTALL) // not awaited: installing never delays the session
    const continuing = new Set() // sessions the guard sent back to work since they were last prompted
    const subagents = new Map() // session ID -> whether it is a subagent (a child session)

    async function isSubagent(sessionID) {
      if (!subagents.has(sessionID)) {
        try {
          subagents.set(sessionID, Boolean((await ctx.session.get({ sessionID })).parentID))
        } catch (error) {
          return false // unknown: guarded as a session, which is still bounded
        }
      }
      return subagents.get(sessionID)
    }

    // A prompt starts a fresh turn: a person's, or a parent's to its subagent. The guard's own message is synthetic,
    // which runs no prompt hook. Compaction keeps the session's ID and runs no prompt hook, so it changes nothing here.
    await ctx.session.hook("prompt", (event) => {
      continuing.delete(event.sessionID)
    })

    await ctx.session.hook("experimental.idle", async (event) => {
      const sessionID = event.sessionID
      try {
        const verdict = await decide(directory, sessionID, continuing.has(sessionID), await isSubagent(sessionID))
        if (verdict === null) return
        if (verdict.decision !== "block") {
          continuing.delete(sessionID)
          if (verdict.notice) console.warn(verdict.notice)
          return
        }
        continuing.add(sessionID)
        await ctx.session.synthetic({ sessionID, text: verdict.reason, metadata: { source: "engine-stop-guard" } })
      } catch (error) {
        console.error("engine-stop-guard: could not send the session back: " + error.message)
      }
    })
  },
}
