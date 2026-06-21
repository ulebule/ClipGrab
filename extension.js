"use strict";

const vscode = require("vscode");
const cp = require("child_process");
const fs = require("fs");
const path = require("path");

const PROVIDER_ID = "clipgrab";

/** @type {vscode.OutputChannel} */
let output;

function log(message) {
  if (output) {
    output.appendLine(`[${new Date().toISOString()}] ${message}`);
  }
}

/** Absolute path to the Python executable inside a venv directory. */
function venvPython(venvDir) {
  return process.platform === "win32"
    ? path.join(venvDir, "Scripts", "python.exe")
    : path.join(venvDir, "bin", "python");
}

/** Run a command, resolving on exit code 0 and rejecting otherwise. */
function run(command, args, options) {
  return new Promise((resolve, reject) => {
    log(`$ ${command} ${args.join(" ")}`);
    const child = cp.spawn(command, args, { ...options });
    let stderr = "";
    child.stderr.on("data", (d) => {
      stderr += d.toString();
    });
    child.on("error", reject);
    child.on("close", (code) => {
      if (code === 0) {
        resolve();
      } else {
        reject(new Error(`"${command}" exited with code ${code}\n${stderr}`));
      }
    });
  });
}

/**
 * Ensure a virtual environment with the required dependencies exists, creating
 * it on first use. Returns the path to the venv's Python executable.
 * @param {vscode.ExtensionContext} context
 */
async function ensureVenv(context) {
  const storageDir = context.globalStorageUri.fsPath;
  const venvDir = path.join(storageDir, "venv");
  const py = venvPython(venvDir);
  const stampFile = path.join(venvDir, ".clipgrab-ready");

  if (fs.existsSync(py) && fs.existsSync(stampFile)) {
    return py;
  }

  const basePython = vscode.workspace
    .getConfiguration("clipgrab")
    .get("pythonPath", "python3");
  const requirements = path.join(context.extensionUri.fsPath, "requirements.txt");

  await vscode.window.withProgress(
    {
      location: vscode.ProgressLocation.Notification,
      title: "ClipGrab: preparing Python environment…",
      cancellable: false,
    },
    async () => {
      fs.mkdirSync(storageDir, { recursive: true });
      if (!fs.existsSync(py)) {
        await run(basePython, ["-m", "venv", venvDir]);
      }
      await run(py, ["-m", "pip", "install", "--upgrade", "pip"]);
      await run(py, ["-m", "pip", "install", "-r", requirements]);
      fs.writeFileSync(stampFile, "ok");
    }
  );

  return py;
}

/**
 * @param {vscode.ExtensionContext} context
 */
function activate(context) {
  output = vscode.window.createOutputChannel("ClipGrab");
  context.subscriptions.push(output);

  const serverScript = path.join(context.extensionUri.fsPath, "mcp_server.py");
  const version = context.extension.packageJSON.version;

  const provider = {
    provideMcpServerDefinitions() {
      // The command is finalized in resolveMcpServerDefinition once the venv is
      // ready. Provide the base Python here so the definition is valid.
      const basePython = vscode.workspace
        .getConfiguration("clipgrab")
        .get("pythonPath", "python3");
      return [
        new vscode.McpStdioServerDefinition(
          "ClipGrab",
          basePython,
          [serverScript],
          {},
          version
        ),
      ];
    },

    async resolveMcpServerDefinition(server) {
      const python = await ensureVenv(context);
      const resolved = new vscode.McpStdioServerDefinition(
        server.label,
        python,
        [serverScript],
        {},
        version
      );
      const folder = vscode.workspace.workspaceFolders?.[0];
      if (folder) {
        // Save clipboard images into the user's workspace folder by default.
        resolved.cwd = folder.uri;
      }
      return resolved;
    },
  };

  context.subscriptions.push(
    vscode.lm.registerMcpServerDefinitionProvider(PROVIDER_ID, provider)
  );

  log("ClipGrab extension activated.");
}

function deactivate() {}

module.exports = { activate, deactivate };
