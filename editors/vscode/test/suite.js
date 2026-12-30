// Runs inside VS Code (test/run.js), with the extension installed from its .vsix.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vscode = require("vscode");

async function until(what, get, seconds = 30) {
  const end = Date.now() + seconds * 1000;
  for (;;) {
    const v = await get();
    if (v) return v;
    if (Date.now() > end) throw new Error("timeout: " + what);
    await new Promise((r) => setTimeout(r, 100));
  }
}

const text = "fn twice(n: int) -> int {\n\treturn n*2\n}\n\nfn main() {\n\tprint(twise(2))\n}\n";

let step = "start";
const begin = (name) => {
  step = name;
  console.log("step: " + name);
};

// a call that never answers fails by name, long before the job of CI is stopped
exports.run = () =>
  Promise.race([
    suite(),
    new Promise((_, no) => setTimeout(() => no(new Error("no answer within 120 s, at: " + step)), 120000)),
  ]);

async function suite() {
  const at = (l, c) => new vscode.Position(l, c);
  const ask = (command, ...args) => vscode.commands.executeCommand(command, ...args);
  const ext = vscode.extensions.getExtension("fledge-lang.fledge");
  assert.ok(ext, "the extension is not installed");
  assert.strictEqual(ext.packageJSON.version, process.env.FLEDGE_EXTENSION_VERSION);

  begin("open a file");
  const file = path.join(vscode.workspace.workspaceFolders[0].uri.fsPath, "p.fdg");
  fs.writeFileSync(file, text);
  const doc = await vscode.workspace.openTextDocument(file);
  const editor = await vscode.window.showTextDocument(doc);
  assert.strictEqual(doc.languageId, "fledge");
  assert.strictEqual(editor.options.insertSpaces, false, "tabs");

  begin("activation without fledge");
  // fledge.path names no program yet: the extension is active all the same, and has no errors to show
  await until("activation", () => ext.isActive);
  assert.strictEqual(vscode.languages.getDiagnostics(doc.uri).length, 0);

  begin("a new fledge.path");
  // the right path starts the server, without a reload of the window
  await vscode.workspace.getConfiguration("fledge").update("path", process.env.FLEDGE_UNDER_TEST, vscode.ConfigurationTarget.Global);
  const errors = () => vscode.languages.getDiagnostics(doc.uri);
  await until("the error of the file", () => errors().length === 1);
  assert.strictEqual(String(errors()[0].code.value ?? errors()[0].code), "FDG0005");

  begin("hover, symbols, completion");
  const hovers = await ask("vscode.executeHoverProvider", doc.uri, at(1, 8));
  assert.ok(JSON.stringify(hovers.map((h) => h.contents.map((c) => c.value))).includes("n: int"), "hover");
  const symbols = await ask("vscode.executeDocumentSymbolProvider", doc.uri);
  assert.deepStrictEqual(symbols.map((s) => s.name), ["twice", "main"]);
  const items = await ask("vscode.executeCompletionItemProvider", doc.uri, at(5, 7));
  assert.ok(items.items.some((i) => (i.label.label ?? i.label) === "twice"), "completion");

  begin("quick fix");
  // the fix of the error as a quick fix. In CI the first answer of a new VS Code once had none, and once VS Code
  // cancelled the question ("Canceled"), so ask again
  const fix = await until("the quick fix", async () => {
    try {
      const actions = await ask("vscode.executeCodeActionProvider", doc.uri, errors()[0].range, vscode.CodeActionKind.QuickFix.value);
      return actions.find((a) => a.edit);
    } catch (e) {
      if (!/cancel/i.test(String(e))) throw e;
    }
  });
  assert.ok(await vscode.workspace.applyEdit(fix.edit));
  assert.ok(doc.getText().includes("twice(2)"), doc.getText());
  await until("no error after the fix", () => errors().length === 0);

  begin("definition");
  const places = await ask("vscode.executeDefinitionProvider", doc.uri, at(5, 9));
  assert.strictEqual((places[0].targetRange ?? places[0].range).start.line, 0, "definition");

  begin("format on save");
  // format on save is on for Fledge. In its first seconds a new VS Code (1.151) saves without formatting, so try again
  await until("format on save", async () => {
    await editor.edit((e) => e.replace(doc.lineAt(1).range, "    return n * 2"));
    assert.ok(await doc.save());
    return fs.readFileSync(file, "utf8") === text.replace("twise", "twice");
  });

  begin("restart");
  // the command starts a new server, which checks again
  await ask("fledge.restartServer");
  await editor.edit((e) => e.replace(new vscode.Range(at(5, 7), at(5, 12)), "twise"));
  await until("the error after a restart", () => errors().length === 1);

  begin("launch without a program");
  const config = { type: "fledge", request: "launch", name: "no program" };
  assert.strictEqual(await vscode.debug.startDebugging(undefined, config).then(Boolean, () => false), false, "a launch without a program");
}
