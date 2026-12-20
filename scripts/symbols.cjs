// Parse only the supplied text. Never load project configuration or execute user code.
'use strict';
const ts = require('../node_modules/typescript');
const {source, extension, names} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const file = ts.createSourceFile('input' + extension, source, ts.ScriptTarget.Latest, true);
const hits = [];
function visit(node) {
  let item = node;
  if ((ts.isVariableDeclaration(node) || ts.isPropertyDeclaration(node) || ts.isPropertyAssignment(node))
      && node.initializer && (ts.isArrowFunction(node.initializer) || ts.isFunctionExpression(node.initializer))) {
    if (ts.isVariableDeclaration(node) && ts.isVariableDeclarationList(node.parent)
        && node.parent.declarations.length === 1 && ts.isVariableStatement(node.parent.parent)) {
      item = node.parent.parent;
    }
  } else if (!(ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node)
      || ts.isGetAccessor(node) || ts.isSetAccessor(node)) || !node.body) {
    return ts.forEachChild(node, visit);
  }
  if (node.name && ts.isIdentifier(node.name)) {
    const name = node.name.text;
    const owner = node.parent.name?.text ?? node.parent.parent?.name?.text;
    if (names.includes(name) || (owner && names.includes(owner + '.' + name))) {
      const start = item.getStart(file), end = item.getEnd();
      hits.push([file.getLineAndCharacterOfPosition(start).line + 1,
                 file.getLineAndCharacterOfPosition(end - 1).line + 1, source.slice(start, end)]);
    }
  }
  ts.forEachChild(node, visit);
}
if (!file.parseDiagnostics.length) visit(file);
process.stdout.write(JSON.stringify(hits.length === 1 ? hits[0] : null));
