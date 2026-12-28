// Fledge for VS Code: starts `fledge lsp` (spec/editors.md) and talks to it with vscode-languageclient;
// debugging runs `fledge dap` (spec/debugging.md).
const vscode = require("vscode");
const { LanguageClient } = require("vscode-languageclient/node");

let client;
let output;
let watcher;
let last = Promise.resolve(); // one start or restart at a time

async function start() {
  const cmd = fledgePath();
  const server = { command: cmd, args: ["lsp"] };
  client = new LanguageClient(
    "fledge",
    "Fledge",
    { run: server, debug: server },
    {
      documentSelector: [
        { scheme: "file", language: "fledge" },
        { scheme: "untitled", language: "fledge" },
      ],
      outputChannel: output,
      synchronize: { fileEvents: watcher },
    },
  );
  try {
    await client.start();
  } catch (e) {
    const open = "Open Settings";
    // not awaited: the message stays until somebody closes it
    vscode.window
      .showErrorMessage(`Fledge: cannot start \`${cmd} lsp\` (${e.message || e}). Install fledge or set fledge.path.`, open)
      .then((answer) => answer === open && vscode.commands.executeCommand("workbench.action.openSettings", "fledge.path"));
  }
}

async function stop() {
  const old = client;
  client = undefined;
  // a client whose server never started, or has crashed, refuses to stop: a new one takes its place all the same
  if (old) await old.stop().catch(() => {});
}

function restart() {
  last = last.then(stop).then(start);
  return last;
}

function fledgePath() {
  return vscode.workspace.getConfiguration("fledge").get("path") || "fledge";
}

// F5 without a launch.json debugs the .fdg file in the editor.
const configs = {
  resolveDebugConfiguration(folder, config) {
    if (!config.type && !config.request && !config.name) {
      const ed = vscode.window.activeTextEditor;
      if (!ed || ed.document.languageId !== "fledge") return config;
      return { type: "fledge", request: "launch", name: "Debug Fledge program", program: ed.document.fileName, cwd: folder ? folder.uri.fsPath : undefined };
    }
    if (!config.program) {
      // not awaited: the start would wait until somebody closes the message
      vscode.window.showErrorMessage("Fledge: the launch configuration needs a `program`, the main .fdg file");
      return undefined;
    }
    return config;
  },
};

function activate(context) {
  context.subscriptions.push(
    vscode.debug.registerDebugAdapterDescriptorFactory("fledge", {
      createDebugAdapterDescriptor: () => new vscode.DebugAdapterExecutable(fledgePath(), ["dap"]),
    }),
    vscode.debug.registerDebugConfigurationProvider("fledge", configs),
  );
  output = vscode.window.createOutputChannel("Fledge");
  watcher = vscode.workspace.createFileSystemWatcher("**/*.fdg");
  context.subscriptions.push(
    output,
    watcher,
    vscode.commands.registerCommand("fledge.restartServer", restart),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (e.affectsConfiguration("fledge.path")) restart();
    }),
  );
  return restart();
}

function deactivate() {
  return last.then(stop);
}

module.exports = { activate, deactivate };
