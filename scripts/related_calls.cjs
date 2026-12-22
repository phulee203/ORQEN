// Parse bounded local source text only; never load project configuration or execute code.
'use strict';
const ts = require('../node_modules/typescript');
const payload = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const names = new Set(Array.isArray(payload.names) ? payload.names : []);
const limit = Number.isInteger(payload.limit) ? Math.max(0, Math.min(payload.limit, 32)) : 8;

function sourceFile(row) {
  return ts.createSourceFile(row.path, row.source, ts.ScriptTarget.Latest, true);
}

function declaredName(node) {
  if (ts.isFunctionDeclaration(node) || ts.isMethodDeclaration(node)
      || ts.isGetAccessor(node) || ts.isSetAccessor(node)) {
    return node.name && ts.isIdentifier(node.name) ? node.name.text : null;
  }
  if ((ts.isVariableDeclaration(node) || ts.isPropertyDeclaration(node))
      && ts.isIdentifier(node.name) && node.initializer
      && (ts.isArrowFunction(node.initializer) || ts.isFunctionExpression(node.initializer))) {
    return node.name.text;
  }
  return null;
}

const counts = new Map();
for (const row of Array.isArray(payload.targets) ? payload.targets : []) {
  const file = sourceFile(row);
  if (file.parseDiagnostics.length) continue;
  function visit(node) {
    const name = declaredName(node);
    if (name && names.has(name)) counts.set(name, (counts.get(name) || 0) + 1);
    ts.forEachChild(node, visit);
  }
  visit(file);
}
const targets = new Set([...counts].filter(([, count]) => count === 1).map(([name]) => name));
const found = [];
const seen = new Set();
for (const row of Array.isArray(payload.files) ? payload.files : []) {
  if (found.length >= limit) break;
  const file = sourceFile(row);
  if (file.parseDiagnostics.length) continue;
  function visit(node) {
    if (found.length >= limit) return;
    if (ts.isCallExpression(node)) {
      const expression = node.expression;
      const name = ts.isIdentifier(expression) ? expression.text
        : ts.isPropertyAccessExpression(expression) ? expression.name.text : null;
      const key = row.path + ':' + name + ':' + node.getStart(file);
      if (name && targets.has(name) && !seen.has(key)) {
        seen.add(key);
        found.push({path: row.path,
                    line: file.getLineAndCharacterOfPosition(node.getStart(file)).line + 1,
                    symbol: name});
      }
    }
    ts.forEachChild(node, visit);
  }
  visit(file);
}
process.stdout.write(JSON.stringify(found));
