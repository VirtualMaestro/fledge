# Fledge for VS Code

Highlighting for `.fdg` files and the language server of the `fledge` command (`fledge lsp`):
errors and warnings as you type (the same as `fledge check`), their fixes as quick fixes and
"Fix all" (`fledge fix`), formatting on save (`fledge fmt`, tabs), hover with types, go to
definition, the outline, and completion of names, fields and module functions. F5 debugs the open file
(`fledge dap`, needs lldb-dap; `fledge doctor` says whether it is there).

Needs `fledge` on the PATH, or its full path in the setting `fledge.path`; a new path takes effect at once.

Install from the [repository](https://github.com/chromealex/fledge): `cd editors/vscode && npm ci && npm run package`,
then `code --install-extension fledge.vsix`. More: `fledge spec editors`.
