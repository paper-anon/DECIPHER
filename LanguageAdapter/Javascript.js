const acorn = require('acorn');
const fs = require("fs");

const filePath = process.argv[2];
if (!filePath) {
  console.error("No file path provided.");
  process.exit(1);
}

const code = fs.readFileSync(filePath, "utf8");
const ast = acorn.parse(code, { ecmaVersion: "latest" });
const asyncFunctions = new Set();

function countSequences(node) {
  let sequenceCount = 0;

  function countBlockSequences(statements) {
    if (Array.isArray(statements) && statements.length > 1) {
      sequenceCount += statements.length - 1;
    }
  }

  function traverse(node) {
    if (!node || typeof node.type !== 'string') return;

    // Check standard block containers
    if (node.body) {
      if (Array.isArray(node.body)) {
        countBlockSequences(node.body);
        for (const stmt of node.body) traverse(stmt);
      } else {
        traverse(node.body); // e.g., single statement function body
      }
    }

    // Handle else blocks
    if (node.alternate) {
      if (Array.isArray(node.alternate)) {
        countBlockSequences(node.alternate);
        for (const stmt of node.alternate) traverse(stmt);
      } else {
        traverse(node.alternate);
      }
    }

    // Handle catch and finally in try-catch-finally
    if (node.type === 'TryStatement') {
      if (node.handler && node.handler.body && node.handler.body.body) {
        countBlockSequences(node.handler.body.body);
        for (const stmt of node.handler.body.body) traverse(stmt);
      }
      if (node.finalizer && node.finalizer.body) {
        countBlockSequences(node.finalizer.body);
        for (const stmt of node.finalizer.body) traverse(stmt);
      }
    }

    // Traverse all child nodes
    for (let key in node) {
      const child = node[key];
      if (Array.isArray(child)) {
        for (const c of child) traverse(c);
      } else if (child && typeof child.type === 'string') {
        traverse(child);
      }
    }
  }

  traverse(node);
  return sequenceCount;
}

// Get the async functions declarations
function collectAsyncFunctions(node) {
  if (node.type === 'FunctionDeclaration' && node.async && node.id && node.id.name) {
    asyncFunctions.add(node.id.name);
  }

  for (let key in node) {
    const child = node[key];

    if (Array.isArray(child)) {
      for (const c of child) {
        if (c && typeof c.type === 'string') {
          collectAsyncFunctions(c);
        }
      }
    } else if (child && typeof child.type === 'string') {
      collectAsyncFunctions(child);
    }
  }
}

// Collect the existing functions
collectAsyncFunctions(ast);


function analyzeCognitiveComplexity(node, currentFunctionName = null) {
  let opcomplexity = 0;
  let arComplexity = 0;

  const complexityWeights = {
    IfStatement: 3,
    ForStatement: 7,
    ForOfStatement: 7,
    ForInStatement: 7,
    WhileStatement: 8,
    DoWhileStatement: 7,
    SwitchStatement: 4,
    CallExpression: 7
  };

  if (node.type === 'FunctionDeclaration' && node.id && node.id.name) {
    currentFunctionName = node.id.name; // Store if function declaration
  }
  else if (node.type === 'ClassDeclaration' || node.type === 'VariableDeclaration') {
    arComplexity += 1; // Check architectural complexity
  }

  if (node.type === 'CallExpression') {
    opcomplexity += complexityWeights.CallExpression; // Normal function call

    if (node.callee.type === 'Identifier' && node.callee.name === currentFunctionName) {
      opcomplexity += 4; // + Recursion
    }

    if (node.callee.type === 'MemberExpression' && node.callee.object.name === 'process' && node.callee.property.name === 'on') {
      opcomplexity += 15; // + Interrupt
    }

    if (node.type === 'AwaitExpression' && node.argument && node.argument.type === 'CallExpression' && node.argument.callee.type === 'Identifier' && asyncFunctions.has(node.argument.callee.name)) {
      opcomplexity += 8; // If parallel function is called
    }

  }
  else if (complexityWeights.hasOwnProperty(node.type)) {
    opcomplexity += complexityWeights[node.type];
  }

  for (let key in node) {
    const child = node[key];

    if (Array.isArray(child)) {
      for (const c of child) {
        if (c && typeof c.type === 'string') {
          mixedComplexity = analyzeCognitiveComplexity(c, currentFunctionName);
          opcomplexity += mixedComplexity[0]
          arComplexity += mixedComplexity[1]
        }
      }
    } else if (child && typeof child.type === 'string') {
      mixedComplexity = analyzeCognitiveComplexity(child, currentFunctionName);
      opcomplexity += mixedComplexity[0]
      arComplexity += mixedComplexity[1]
    }
  }

  return [opcomplexity, arComplexity];
}

let totalOperationalComplexity = 0;
let totalArchitecturalComplexity = 0;


// Analyze all top-level statements
for (const node of ast.body) {
  mixedTotalOperationalComplexity = analyzeCognitiveComplexity(node);
  totalOperationalComplexity += mixedTotalOperationalComplexity[0]
  totalArchitecturalComplexity += mixedTotalOperationalComplexity[1]
}

const sequenceCount = countSequences(ast);
totalOperationalComplexity += sequenceCount;


totalComplexity = totalOperationalComplexity * totalArchitecturalComplexity
console.log(`${totalComplexity}`);
