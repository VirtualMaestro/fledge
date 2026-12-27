// The packed extension in a real VS Code: installs fledge.vsix into an empty profile and runs test/suite.js there, in the
// oldest VS Code that package.json allows and in the newest one. Downloads both (code.visualstudio.com) into .vscode-test.
// Usage: npm run package && node test/run.js FLEDGE [VERSION...]     (on Linux without a screen: xvfb-run -a node ...)
const cp = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { downloadAndUnzipVSCode, resolveCliPathFromVSCodeExecutablePath, runTests } = require("@vscode/test-electron");

const root = path.dirname(__dirname);
const manifest = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
const vsix = path.join(root, "fledge.vsix");
const [fledge, ...asked] = process.argv.slice(2);
const versions = asked.length ? asked : [manifest.engines.vscode.replace("^", ""), "stable"];

async function check(version, dir) {
  const code = await downloadAndUnzipVSCode({ version, cachePath: path.join(root, ".vscode-test") });
  const dirs = ["--extensions-dir", path.join(dir, "extensions"), "--user-data-dir", path.join(dir, "user")];
  const win = process.platform === "win32";
  const cli = resolveCliPathFromVSCodeExecutablePath(code);
  cp.execFileSync(win ? `"${cli}"` : cli, [...dirs, "--install-extension", vsix], { stdio: "inherit", shell: win });
  const work = path.join(dir, "work");
  fs.mkdirSync(work);
  fs.mkdirSync(path.join(dir, "user", "User"), { recursive: true });
  // the first start finds no fledge: the suite sets the right path later, as somebody who installs it afterwards does
  fs.writeFileSync(path.join(dir, "user", "User", "settings.json"), JSON.stringify({ "fledge.path": path.join(dir, "missing") }));
  await runTests({
    vscodeExecutablePath: code,
    extensionDevelopmentPath: path.join(__dirname, "host"),
    extensionTestsPath: path.join(__dirname, "suite.js"),
    extensionTestsEnv: { FLEDGE_UNDER_TEST: path.resolve(fledge), FLEDGE_EXTENSION_VERSION: manifest.version },
    launchArgs: [work, ...dirs, "--disable-workspace-trust", "--disable-gpu"],
  });
}

(async () => {
  if (!fledge || !fs.existsSync(vsix)) throw new Error("usage: npm run package && node test/run.js FLEDGE [VERSION...]");
  for (const version of versions) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "fdg-"));
    try {
      await check(version, dir);
      console.log(`VS Code ${version}: extension tests passed`);
    } finally {
      fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 });
    }
  }
})().catch((e) => {
  console.log("FAIL VS Code extension: " + (e.stack || e));
  process.exit(1);
});
