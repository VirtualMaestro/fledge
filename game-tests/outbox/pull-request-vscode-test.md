# VS Code extension test asks again for the quick fix

branch: fix-vscode-test

Hi Alex,

the test of the VS Code extension stopped once on Linux with "no quick fix", on a branch that does not touch the server; I do not know why the first answer had none. The test already tries formatting on save again in such a case, so now it asks again for the quick fix too, up to 30 s. Another time (#162) VS Code itself cancelled the question with "Canceled"; then it asks again too. Any other error still fails the test. It was green on Linux and Windows.

Thanks
