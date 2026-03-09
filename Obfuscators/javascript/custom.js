const fs = require("fs");
const path = require("path");
const acorn = require("acorn");
const estraverse = require("estraverse");
const escodegen = require("escodegen");

class Obfuscator {
    constructor() {}
    // To make sure the self generated names are not the same by accident
    iterator = 0;

    // Generates the random names for deobfuscation
    deobfuscate_name(prefix = "", length = 8) {
        // so every generated name is different
        this.iterator += 1;
        
        const randomChars = (count) =>
            Array.from({ length: count }, () =>
            String.fromCharCode(65 + Math.floor(Math.random() * 26))
            ).join("");
        
        const halfLength = Math.round(length / 2);
        
        return (
            prefix +
            randomChars(halfLength) +
            this.iterator.toString() +
            randomChars(halfLength)
        );
    }

    // Generate names for new functions, classes etc.
    randomName(prefix = "", length = 8) {
      this.iterator += 1;
    
      const words = [
        "make", "build", "create", "init", "set", "get", "update", "delete", "check",
        "helper", "process", "task", "run", "load", "save", "data", "item", "object",
        "manager", "handler", "worker", "job", "engine", "module", "system", "value",
        "function", "class", "variable", "method", "identifier"
      ];
    
      const k = Math.random() < 0.5 ? 1 : 2;
    
      const shuffled = [...words].sort(() => 0.5 - Math.random());
      const parts = shuffled.slice(0, k);
    
      const name =
        parts[0] +
        parts
          .slice(1)
          .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
          .join("");
    
      return `${prefix}${name}${this.iterator}`;
    }

    // Renaming all classes, functions and variables. To prevent errors nothing what is not defined in the script is renamed (like build in functions etc.)
    rename(code) {
      const nameMap = {};
      const userNames = new Set();
    
      const getUserDefined = (tree) => {
        const addParam = (param) => {
          if (!param) return;
          if (param.type === "Identifier") userNames.add(param.name);
          else if (param.type === "AssignmentPattern" && param.left.type === "Identifier")
            userNames.add(param.left.name);
          else if (param.type === "RestElement" && param.argument.type === "Identifier")
            userNames.add(param.argument.name);
        };
    
        estraverse.traverse(tree, {
          enter(node, parent) {
            if (node.type === "ClassDeclaration" && node.id && node.id.type === "Identifier") {
              userNames.add(node.id.name);
            } else if (node.type === "FunctionDeclaration" && node.id && node.id.type === "Identifier") {
              userNames.add(node.id.name);
              if (Array.isArray(node.params)) node.params.forEach(addParam);
            } else if (node.type === "VariableDeclarator" && node.id && node.id.type === "Identifier") {
              userNames.add(node.id.name);
            }
    
            else if (node.type === "MethodDefinition" && !node.computed && node.key && node.key.type === "Identifier") {
              if (node.key.name !== "constructor") userNames.add(node.key.name);
            }
    
            else if (node.type === "Property" && !node.computed && node.key && node.key.type === "Identifier") {
              userNames.add(node.key.name);
            }
    
            else if ((node.type === "FunctionExpression" || node.type === "ArrowFunctionExpression") && Array.isArray(node.params)) {
              node.params.forEach(addParam);
            }
    
            else if (node.type === "AssignmentExpression" && node.left && node.left.type === "MemberExpression") {
              const left = node.left;
              if (left.object && left.object.type === "ThisExpression" && !left.computed && left.property.type === "Identifier") {
                userNames.add(left.property.name);
              }
              if (left.object && left.object.type === "MemberExpression" &&
                  left.object.property && left.object.property.type === "Identifier" &&
                  left.object.property.name === "prototype" &&
                  !left.computed && left.property.type === "Identifier") {
                userNames.add(left.property.name);
              }
            }
          }
        });
      };
    
      const getNewName = (oldName) => {
        if (nameMap[oldName]) return nameMap[oldName];
        if (!userNames.has(oldName)) return oldName;
        const newName = this.deobfuscate_name();
        nameMap[oldName] = newName;
        return newName;
      };
    
      const renameIdentifiers = (tree) => {
        const renameParam = (param) => {
          if (!param) return;
          if (param.type === "Identifier") param.name = getNewName(param.name);
          else if (param.type === "AssignmentPattern" && param.left.type === "Identifier")
            param.left.name = getNewName(param.left.name);
          else if (param.type === "RestElement" && param.argument.type === "Identifier")
            param.argument.name = getNewName(param.argument.name);
        };
    
        estraverse.replace(tree, {
          enter(node, parent) {
            if (node.type === "FunctionDeclaration" && node.id && node.id.type === "Identifier") {
              node.id.name = getNewName(node.id.name);
              if (Array.isArray(node.params)) node.params.forEach(renameParam);
            } else if (node.type === "ClassDeclaration" && node.id && node.id.type === "Identifier") {
              node.id.name = getNewName(node.id.name);
            } else if (node.type === "VariableDeclarator" && node.id && node.id.type === "Identifier") {
              node.id.name = getNewName(node.id.name);
            }
    
            else if (node.type === "Identifier") {
              const isMethodKey = parent && parent.type === "MethodDefinition" && parent.key === node;
              const isObjectPropertyKey = parent && parent.type === "Property" && parent.key === node && !parent.computed;
              const isMemberExprProperty = parent && parent.type === "MemberExpression" && parent.property === node && !parent.computed;
              const isPropertyShorthand = parent && parent.type === "Property" && parent.shorthand && parent.value === node;
              const isConstructor = isMethodKey && node.name === "constructor";
    
              if (isConstructor) {
                return;
              }
    
              if (isMethodKey || isObjectPropertyKey) {
                node.name = getNewName(node.name);
                return;
              }
    
              if (isMemberExprProperty) {
                node.name = getNewName(node.name);
                return;
              }
    
              if (isPropertyShorthand) {
                node.name = getNewName(node.name);
                return;
              }
    
              node.name = getNewName(node.name);
            }
          }
        });
    
        return tree;
      };
    
      const renameAll = (code) => {
        const tree = acorn.parse(code, { ecmaVersion: 2023, sourceType: "module" });
        getUserDefined(tree);
        const renamedTree = renameIdentifiers(tree);
        return escodegen.generate(renamedTree);
      };
    
      return renameAll(code);
    }
  
    // Adds always true if-statements. To "change" the control flow, the else conditions return or exit the program or function
    opaquePredicates(code) {
      const tree = acorn.parse(code, { ecmaVersion: 2023, sourceType: "module" });
    
      // only adding the fake if-statements after the imports
      let importCount = 0;
      for (const node of tree.body) {
        if (node.type === "ImportDeclaration") {
          importCount++;
        } else {
          break;
        }
      }
    
      const randomInt = (min, max) =>
        Math.floor(Math.random() * (max - min + 1)) + min;
    
      const randomChoice = (arr) =>
        arr[Math.floor(Math.random() * arr.length)];
    
      const makeLiteralSafe = (num) => {
        if (num < 0) {
          return {
            type: "UnaryExpression",
            operator: "-",
            prefix: true,
            argument: { type: "Literal", value: -num }
          };
        }
        return { type: "Literal", value: num };
      };
    
      const randomConstantExpr = () => {
        const a = randomInt(1, 20);
        const b = randomInt(1, 20);
        const op = randomChoice(["+", "-", "*"]);
        return {
          type: "BinaryExpression",
          operator: op,
          left: makeLiteralSafe(a),
          right: makeLiteralSafe(b)
        };
      };
    
      const alwaysTrueCondition = () => {
        const left = randomConstantExpr();
    
        const evalNode = (node) => {
          if (node.type === "Literal") return node.value;
          if (node.type === "UnaryExpression" && node.operator === "-") {
            return -node.argument.value;
          }
          throw new Error("Unexpected node in evalNode");
        };
    
        const l = evalNode(left.left);
        const r = evalNode(left.right);
    
        let result;
        switch (left.operator) {
          case "+":
            result = l + r;
            break;
          case "-":
            result = l - r;
            break;
          case "*":
            result = l * r;
            break;
        }
    
        return {
          type: "BinaryExpression",
          operator: "===",
          left,
          right: makeLiteralSafe(result)
        };
      };
    
      const randomExpr = () => {
        const a = randomInt(1, 100);
        const b = randomInt(1, 100);
        const op = randomChoice(["+", "-", "*"]);
        return {
          type: "BinaryExpression",
          operator: op,
          left: makeLiteralSafe(a),
          right: makeLiteralSafe(b)
        };
      };
    
      const makeDummyIf = (insideFunction = false) => {
        let orelse;
        if (insideFunction) {
          orelse = [
            {
              type: "ReturnStatement",
              argument: randomExpr()
            }
          ];
        } else {
          orelse = [
            {
              type: "ExpressionStatement",
              expression: {
                type: "CallExpression",
                callee: {
                  type: "MemberExpression",
                  object: { type: "Identifier", name: "process" },
                  property: { type: "Identifier", name: "exit" },
                  computed: false
                },
                arguments: []
              }
            }
          ];
        }
    
        return {
          type: "IfStatement",
          test: alwaysTrueCondition(),
          consequent: {
            type: "BlockStatement",
            body: []
          },
          alternate: {
            type: "BlockStatement",
            body: orelse
          }
        };
      };
    
      const n = Math.round(tree.body.length / 3);
      for (let i = 0; i < n; i++) {
        const pos = randomInt(importCount, tree.body.length);
        tree.body.splice(pos, 0, makeDummyIf(false));
      }
    
      estraverse.traverse(tree, {
        enter: (node) => {
          if (node.type === "FunctionDeclaration" || node.type === "FunctionExpression") {
            node.body.body.unshift(makeDummyIf(true));
          } else if (node.type === "ForStatement" || node.type === "WhileStatement") {
            node.body.body.unshift(makeDummyIf(false));
          }
        }
      });
    
      return escodegen.generate(tree);
    }
  
    // Copy methods wich are called multiple times. Only function calls is not renamed, the others are renamed and the function defintion is copied
    copyMethods(code) {
      const tree = acorn.parse(code, { ecmaVersion: 2023, sourceType: "module" });
  
      const funcDefs = {};
      tree.body.forEach((node) => {
        if (node.type === "FunctionDeclaration") {
          funcDefs[node.id.name] = node;
        }
      });
  
      const calledFuncs = new Set();
      estraverse.traverse(tree, {
        enter(node) {
          if (node.type === "CallExpression" && node.callee.type === "Identifier") {
            calledFuncs.add(node.callee.name);
          }
        }
      });
  
      const usedFuncs = new Set(
        [...calledFuncs].filter((f) => Object.keys(funcDefs).includes(f))
      );
  
      const firstEncounter = {};
      for (const func of usedFuncs) {
        firstEncounter[func] = true;
      }
  
      const nameMapping = {};
  
      estraverse.replace(tree, {
        enter: (node) => {
          if (node.type === "CallExpression" && node.callee && node.callee.type === "Identifier") {
            const fname = node.callee.name;
            if (usedFuncs.has(fname)) {
              if (firstEncounter[fname] === false) {
                const newName = this.randomName();
                node.callee.name = newName;
                nameMapping[newName] = fname;
              } else {
                firstEncounter[fname] = false;
              }
            }
          }
        }
      });
  
      let importCount = 0;
      for (const node of tree.body) {
        if (node.type === "ImportDeclaration") {
          importCount += 1;
        } else {
          break;
        }
      }
  
      const newFuncs = [];
      for (const newName in nameMapping) {
        const origName = nameMapping[newName];
        const orig = funcDefs[origName];
  
        const newFunc = {
          type: "FunctionDeclaration",
          id: { type: "Identifier", name: newName },
          params: orig.params,
          body: orig.body,
          generator: orig.generator || false,
          async: orig.async || false
        };
        newFuncs.push(newFunc);
      }
  
      tree.body.splice(importCount, 0, ...newFuncs);
  
      return escodegen.generate(tree);
    }
  
    // Injects dead code into an existing program. This includes class definitions, function definitions and calls of the generated functions
    deadCodeInsertion(code) {
        const makeRandomFunction = () => {
          const funcName = this.randomName();
          const argName = this.randomName();
    
          return {
            type: "FunctionDeclaration",
            id: { type: "Identifier", name: funcName },
            params: [{ type: "Identifier", name: argName }],
            body: {
              type: "BlockStatement",
              body: [
                {
                  type: "ReturnStatement",
                  argument: {
                    type: "BinaryExpression",
                    operator: "+",
                    left: { type: "Identifier", name: argName },
                    right: { type: "Literal", value: Math.floor(Math.random() * 100) + 1 }
                  }
                }
              ]
            },
            generator: false,
            async: false
          };
        };
    
        const makeRandomClass = () => {
          const className = this.randomName();
        
          const randomLiteral = () => {
            const choices = [
              { type: "Literal", value: Math.floor(Math.random() * 100) },
              { type: "Literal", value: Math.random() < 0.5 },
              { type: "Literal", value: this.randomName() }
            ];
            return choices[Math.floor(Math.random() * choices.length)];
          };
        
          const assignments = Array.from(
            { length: Math.floor(Math.random() * 3) + 1 },
            () => ({
              type: "ExpressionStatement",
              expression: {
                type: "AssignmentExpression",
                operator: "=",
                left: {
                  type: "MemberExpression",
                  object: { type: "ThisExpression" },
                  property: { type: "Identifier", name: this.randomName() },
                  computed: false,
                  optional: false
                },
                right: randomLiteral()
              }
            })
          );
        
          const constructorMethod = {
            type: "MethodDefinition",
            key: { type: "Identifier", name: "constructor" },
            kind: "constructor",
            static: false,
            computed: false,
            value: {
              type: "FunctionExpression",
              id: null,
              params: [],
              body: { type: "BlockStatement", body: assignments },
              async: false,
              generator: false
            }
          };
        
          const methods = Array.from(
            { length: Math.floor(Math.random() * 3) + 1 },
            () => {
              const func = makeRandomFunction();
              func.id.name = "method_" + func.id.name;
              return {
                type: "MethodDefinition",
                key: func.id,
                kind: "method",
                static: false,
                computed: false,
                value: {
                  type: "FunctionExpression",
                  params: func.params,
                  body: func.body,
                  async: false,
                  generator: false
                }
              };
            }
          );
        
          return {
            type: "ClassDeclaration",
            id: { type: "Identifier", name: className },
            superClass: null,
            body: {
              type: "ClassBody",
              body: [constructorMethod, ...methods]
            }
          };
        };
        
    
        const injectRandomCode = (targetCode, nClasses = 1, nFuncs = 1) => {
          const tree = acorn.parse(targetCode, { ecmaVersion: 2023 });
    
          for (let i = 0; i < nClasses; i++) {
            const pos = Math.floor(Math.random() * (tree.body.length + 1));
            tree.body.splice(pos, 0, makeRandomClass());
          }
    
          for (let i = 0; i < nFuncs; i++) {
            const pos = Math.floor(Math.random() * (tree.body.length + 1));
            const func = makeRandomFunction();
            tree.body.splice(pos, 0, func);
    
            const callNode = {
              type: "ExpressionStatement",
              expression: {
                type: "CallExpression",
                callee: { type: "Identifier", name: func.id.name },
                arguments: [{ type: "Literal", value: Math.floor(Math.random() * 1000) + 1 }]
              }
            };
    
            const insertPos = Math.min(
              tree.body.length,
              pos + func.body.body.length + 1 + Math.floor(Math.random() * 2)
            );
            tree.body.splice(insertPos, 0, callNode);
          }
    
          return escodegen.generate(tree);
        };
    
        const treeLength = acorn.parse(code, { ecmaVersion: 2023 }).body.length;
        return injectRandomCode(code, Math.round(treeLength / 3), Math.round(treeLength / 3));
      }
  }


// main
let args = process.argv.slice(2);


const obfuscator = new Obfuscator();
const file = args[0];
let code = fs.readFileSync(file, { encoding: "utf-8" });

if (args[2] === "y") {code = obfuscator.opaquePredicates(code);}
if (args[3] === "y") {code = obfuscator.copyMethods(code);}
if (args[4] === "y") {code = obfuscator.deadCodeInsertion(code);}
if (args[1] === "y") {code = obfuscator.rename(code);}

const dir = path.dirname(file);
const base = path.basename(file, path.extname(file));
const outputFile = path.join(dir, base + "-obf.js");
fs.writeFileSync(outputFile, code, { encoding: "utf-8" });
