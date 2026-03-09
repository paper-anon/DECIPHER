<?php
require __DIR__ . '/vendor/autoload.php';

use PhpParser\ParserFactory;
use PhpParser\PrettyPrinter;
use PhpParser\BuilderFactory;
use PhpParser\Node;
use PhpParser\NodeTraverser;
use PhpParser\NodeVisitorAbstract;

class Obfuscator {
    // To make sure the self-generated names are not the same by accident
    private static int $iterator = 0;

    // Generates the random names for deobfuscation
    public function deobfuscate_name(string $prefix = "", int $length = 8): string {
        self::$iterator++;

        $half = (int) round($length / 2);
        $letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';

        $randomPart1 = '';
        $randomPart2 = '';

        for ($i = 0; $i < $half; $i++) {
            $randomPart1 .= $letters[random_int(0, strlen($letters) - 1)];
            $randomPart2 .= $letters[random_int(0, strlen($letters) - 1)];
        }

        return $prefix . $randomPart1 . self::$iterator . $randomPart2;
    }

    // Generate names for new functions, classes etc.
    public function random_name(string $prefix = "", int $length = 8): string {
        self::$iterator++;
    
        $words = [
            "make", "build", "create", "init", "set", "get", "update", "delete", "check",
            "helper", "process", "task", "run", "load", "save", "data", "item", "object",
            "manager", "handler", "worker", "job", "engine", "module", "system", "value",
            "function", "class", "variable", "method", "identifier"
        ];
    
        $k = rand(1, 2);
        $keys = array_rand($words, $k);
    
        if ($k === 1) {
            $parts = [$words[$keys]];
        } else {
            $parts = [$words[$keys[0]], $words[$keys[1]]];
        }
    
        $name = $parts[0];
        if (count($parts) > 1) {
            $name .= ucfirst($parts[1]);
        }
    
        return $prefix . $name . self::$iterator;
    }

    // Injects dead code into an existing program. This includes class definitions, function definitions and calls of the generated functions
    public function dead_code_insertion(string $code): string {
        $parser  = (new ParserFactory())->createForNewestSupportedVersion();
        $printer = new PrettyPrinter\Standard;
        $factory = new BuilderFactory();
    
        $make_random_function = function() use ($factory) {
            $func_name = $this->random_name();
            $arg_name  = $this->random_name();
            $rand      = random_int(1, 100);
    
            $func = $factory->function($func_name)
                ->addParam($factory->param($arg_name))
                ->addStmt(new Node\Stmt\Return_(
                    new Node\Expr\BinaryOp\Plus(
                        new Node\Expr\Variable($arg_name),
                        new Node\Scalar\LNumber($rand)
                    )
                ))
                ->getNode();
    
            return [$func_name, $func, $arg_name];
        };
    
        $make_random_class = function() use ($factory) {
            $class_name = $this->random_name();
            $class      = $factory->class($class_name);
    
            $n_attr = random_int(1, 3);
            for ($i = 0; $i < $n_attr; $i++) {
                $prop_name = $this->random_name();
                $value     = random_int(1, 1000);
                $class->addStmt(
                    $factory->property($prop_name)
                        ->makePublic()
                        ->setDefault($value)
                );
            }
    
            $n_methods = random_int(1, 3);
            for ($i = 0; $i < $n_methods; $i++) {
                $method_name = "method_" . $this->random_name();
                $arg_name    = $this->random_name();
                $rand        = random_int(1, 100);
    
                $method = $factory->method($method_name)
                    ->makePublic()
                    ->addParam($factory->param($arg_name))
                    ->addStmt(new Node\Stmt\Return_(
                        new Node\Expr\BinaryOp\Plus(
                            new Node\Expr\Variable($arg_name),
                            new Node\Scalar\LNumber($rand)
                        )
                    ))
                    ->getNode();
    
                $class->addStmt($method);
            }
    
            return $class->getNode();
        };
    
        $inject_random_code = function(array $ast, int $n_classes, int $n_funcs)
            use ($make_random_class, $make_random_function)
        {
            for ($i = 0; $i < $n_classes; $i++) {
                $pos = random_int(0, count($ast));
                array_splice($ast, $pos, 0, [$make_random_class()]);
            }
    
            for ($i = 0; $i < $n_funcs; $i++) {
                [$func_name, $func_node] = $make_random_function();
                $pos = random_int(0, count($ast));
                array_splice($ast, $pos, 0, [$func_node]);
    
                $call_node = new Node\Stmt\Expression(
                    new Node\Expr\FuncCall(
                        new Node\Name($func_name),
                        [new Node\Arg(new Node\Scalar\LNumber(random_int(1, 1000)))]
                    )
                );
    
                $insert_pos = random_int($pos, count($ast));
                array_splice($ast, $insert_pos, 0, [$call_node]);
            }
    
            return $ast;
        };
    
        $ast = $parser->parse($code);
    
        $length = count($ast);
        $ast    = $inject_random_code($ast, (int) round($length / 3), (int) round($length / 3));
    
        return $printer->prettyPrintFile($ast);
    }

    // Renaming all classes, functions and variables. To prevent errors nothing what is not defined in the script is renamed (like build in functions etc.)
    public function rename(string $code): string {
        $parser = (new ParserFactory())->createForNewestSupportedVersion();
        $printer = new PrettyPrinter\Standard;
        $nameMap = [];
        $userNames = [];
    
        $isDunder = function(string $name): bool {
            return str_starts_with($name, "__");
        };
    
        $ast = $parser->parse($code);
    
        $traverser = new NodeTraverser();
    
        $traverser->addVisitor(new class($userNames, $isDunder) extends NodeVisitorAbstract {
            private $userNames;
            private $isDunder;
    
            public function __construct(&$userNames, $isDunder) {
                $this->userNames = &$userNames;
                $this->isDunder = $isDunder;
            }
    
            public function enterNode(Node $node) {
                if ($node instanceof Node\Stmt\Class_) {
                    if (!($this->isDunder)($node->name->toString())) {
                        $this->userNames[] = $node->name->toString();
                    }
                }
                elseif ($node instanceof Node\Stmt\Function_) {
                    if (!($this->isDunder)($node->name->toString())) {
                        $this->userNames[] = $node->name->toString();
                    }
                }
                elseif ($node instanceof Node\Stmt\ClassMethod) {
                    if (!($this->isDunder)($node->name->toString())) {
                        $this->userNames[] = $node->name->toString();
                    }
                }
                elseif ($node instanceof Node\Expr\Assign) {
                    if ($node->var instanceof Node\Expr\Variable && is_string($node->var->name)) {
                        $this->userNames[] = $node->var->name;
                    }
                }
            }
        });
    
        $traverser->traverse($ast);
        $getNewName = function(string $oldName) use (&$nameMap, &$userNames, $isDunder) {
            if ($isDunder($oldName)) return $oldName;
            if (isset($nameMap[$oldName])) return $nameMap[$oldName];
            if (!in_array($oldName, $userNames, true)) return $oldName;
    
            $newName = $this->deobfuscate_name();
            $nameMap[$oldName] = $newName;
            return $newName;
        };
    
        $traverser = new NodeTraverser();
        $traverser->addVisitor(new class($getNewName, $isDunder) extends NodeVisitorAbstract {
            private $getNewName;
            private $isDunder;
    
            public function __construct($getNewName, $isDunder) {
                $this->getNewName = $getNewName;
                $this->isDunder = $isDunder;
            }
    
            public function enterNode(Node $node) {
                if ($node instanceof Node\Stmt\Class_) {
                    if (!($this->isDunder)($node->name->toString())) {
                        $node->name = new Node\Identifier(($this->getNewName)($node->name->toString()));
                    }
                }
                elseif ($node instanceof Node\Stmt\Function_) {
                    if (!($this->isDunder)($node->name->toString())) {
                        $node->name = new Node\Identifier(($this->getNewName)($node->name->toString()));
                    }
                }
                elseif ($node instanceof Node\Stmt\ClassMethod) {
                    if (!($this->isDunder)($node->name->toString())) {
                        $node->name = new Node\Identifier(($this->getNewName)($node->name->toString()));
                    }
                }
                elseif ($node instanceof Node\Param) {
                    if (is_string($node->var->name)) {
                        $node->var->name = ($this->getNewName)($node->var->name);
                    }
                }
                elseif ($node instanceof Node\Expr\Variable && is_string($node->name)) {
                    $node->name = ($this->getNewName)($node->name);
                }
                elseif ($node instanceof Node\Expr\PropertyFetch || $node instanceof Node\Expr\MethodCall) {
                    if ($node->name instanceof Node\Identifier) {
                        $node->name = new Node\Identifier(($this->getNewName)($node->name->toString()));
                    }
                }
                elseif ($node instanceof Node\Expr\FuncCall) {
                    if ($node->name instanceof Node\Name) {
                        $funcName = $node->name->toString();
                        if (!($this->isDunder)($funcName)) {
                            $node->name = new Node\Name(($this->getNewName)($funcName));
                        }
                    }
                }
                elseif ($node instanceof Node\Expr\New_) {
                    if ($node->class instanceof Node\Name) {
                        $className = $node->class->toString();
                        if (!($this->isDunder)($className)) {
                            $node->class = new Node\Name(($this->getNewName)($className));
                        }
                    }
                }
            }
        });
    
        $ast = $traverser->traverse($ast);
        return $printer->prettyPrintFile($ast);
    }

    // Copy methods wich are called multiple times. Only function calls is not renamed, the others are renamed and the function defintion is copied
    public function copy_methods(string $code): string {
        $parser  = (new ParserFactory())->createForNewestSupportedVersion();
        $printer = new PrettyPrinter\Standard();
    
        $ast = $parser->parse($code);
    
        $scopes = [];
        $hasNamespace = false;
        foreach ($ast as $idx => $node) {
            if ($node instanceof Node\Stmt\Namespace_) {
                $hasNamespace = true;
                $nsName = $node->name ? $node->name->toString() : null;
                $stmtsRef = &$ast[$idx]->stmts;
                $scopes['ns:' . ($nsName ?? '')] = [
                    'stmts' => &$stmtsRef,
                    'namespace' => $nsName,
                ];
            }
        }
        if (!$hasNamespace) {
            $stmtsRef = &$ast;
            $scopes['global'] = [
                'stmts' => &$stmtsRef,
                'namespace' => null,
            ];
        }
    
        $funcDefs = [];
        foreach ($scopes as $scopeKey => $scopeData) {
            foreach ($scopeData['stmts'] as $node) {
                if ($node instanceof Node\Stmt\Function_) {
                    $name = $node->name->toString();
                    $funcDefs[$name] = ['node' => $node, 'scope' => $scopeKey];
                }
            }
        }
    
        $calledFuncs = [];
        $tr = new NodeTraverser();
        $tr->addVisitor(new class($calledFuncs) extends NodeVisitorAbstract {
            private $called;
            public function __construct(&$called) { $this->called = &$called; }
            public function enterNode(Node $node) {
                if ($node instanceof Node\Expr\FuncCall && $node->name instanceof Node\Name) {
                    $this->called[$node->name->toString()] = true;
                }
            }
        });
        $tr->traverse($ast);
    
        $usedFuncs = array_values(array_intersect(array_keys($funcDefs), array_keys($calledFuncs)));
        if (count($usedFuncs) === 0) {
            // nothing to do
            return $printer->prettyPrintFile($ast);
        }
    
        $firstEncounter = [];
        foreach ($usedFuncs as $f) { $firstEncounter[$f] = true; }
    
        $existingNames = array_keys($funcDefs);
        $nameMapping = [];
        $generateNewName = function(string $orig) use (&$existingNames, &$nameMapping) {
            do {
                $candidate = $this->random_name();
            } while (in_array($candidate, $existingNames, true) || isset($nameMapping[$candidate]));
            $existingNames[] = $candidate;
            return $candidate;
        };
    
        $tr2 = new NodeTraverser();
        $tr2->addVisitor(new class($firstEncounter, $nameMapping, $usedFuncs, $generateNewName) extends NodeVisitorAbstract {
            private $firstEncounter;
            private $nameMapping;
            private $usedFuncs;
            private $generateNew;
            public function __construct(&$firstEncounter, &$nameMapping, $usedFuncs, $generateNew) {
                $this->firstEncounter = &$firstEncounter;
                $this->nameMapping    = &$nameMapping;
                $this->usedFuncs      = $usedFuncs;
                $this->generateNew    = $generateNew;
            }
            public function enterNode(Node $node) {
                if ($node instanceof Node\Expr\FuncCall && $node->name instanceof Node\Name) {
                    $fname = $node->name->toString();
                    if (in_array($fname, $this->usedFuncs, true)) {
                        if ($this->firstEncounter[$fname] === false) {
                            $newName = call_user_func($this->generateNew, $fname);
                            $node->name = new Node\Name($newName);
                            $this->nameMapping[$newName] = $fname;
                        } else {
                            $this->firstEncounter[$fname] = false;
                        }
                    }
                }
            }
        });
        $tr2->traverse($ast);
    
        if (empty($nameMapping)) {
            return $printer->prettyPrintFile($ast);
        }
    
        $insertsPerScope = [];
        foreach ($nameMapping as $newName => $origName) {
            if (!isset($funcDefs[$origName])) {
                continue;
            }
            $origInfo = $funcDefs[$origName];
            $origNode = $origInfo['node'];
            $scopeKey = $origInfo['scope'];
    
            $clone = new Node\Stmt\Function_(
                new Node\Identifier($newName),
                [
                    'byRef' => $origNode->byRef,
                    'params' => $origNode->params,
                    'returnType' => $origNode->returnType,
                    'stmts' => $origNode->stmts,
                    'attrGroups' => $origNode->attrGroups,
                ]
            );
            $insertsPerScope[$scopeKey][] = $clone;
        }
    
        foreach ($insertsPerScope as $scopeKey => $clones) {
            $stmts = &$scopes[$scopeKey]['stmts'];
            $importCount = 0;
            foreach ($stmts as $n) {
                if ($n instanceof Node\Stmt\Use_) {
                    $importCount++;
                } else {
                    break;
                }
            }
            array_splice($stmts, $importCount, 0, $clones);
        }
    
        return $printer->prettyPrintFile($ast);
    }

    // Adds always true if-statements. To "change" the control flow, the else conditions return or exit the program or function
    public function opaque_predicates(string $code): string {
        $parser = (new ParserFactory())->createForNewestSupportedVersion();
        $printer = new PrettyPrinter\Standard;
    
        $ast = $parser->parse($code);
    
        $importCount = 0;
        foreach ($ast as $node) {
            if ($node instanceof Node\Stmt\Use_) {
                $importCount++;
            } else {
                break;
            }
        }
    
        $random_expr = function() {
            $a = random_int(1, 100);
            $b = random_int(1, 100);
            $ops = ['+', '-', '*'];
            $op = $ops[array_rand($ops)];
    
            switch ($op) {
                case '+': return new Node\Expr\BinaryOp\Plus(new Node\Scalar\LNumber($a), new Node\Scalar\LNumber($b));
                case '-': return new Node\Expr\BinaryOp\Minus(new Node\Scalar\LNumber($a), new Node\Scalar\LNumber($b));
                default:  return new Node\Expr\BinaryOp\Mul(new Node\Scalar\LNumber($a), new Node\Scalar\LNumber($b));
            }
        };
    
        $always_true_condition = function() use ($random_expr) {
            $left = $random_expr();
    
            $value = null;
            if ($left instanceof Node\Expr\BinaryOp\Plus) {
                $value = $left->left->value + $left->right->value;
            } elseif ($left instanceof Node\Expr\BinaryOp\Minus) {
                $value = $left->left->value - $left->right->value;
            } elseif ($left instanceof Node\Expr\BinaryOp\Mul) {
                $value = $left->left->value * $left->right->value;
            }
    
            return new Node\Expr\BinaryOp\Equal(
                $left,
                new Node\Scalar\LNumber($value)
            );
        };
    
        $make_dummy_if = function(bool $insideFunction = false) use ($always_true_condition, $random_expr) {
            if ($insideFunction) {
                $orelse = [new Node\Stmt\Return_($random_expr())];
            } else {
                $orelse = [new Node\Stmt\Expression(
                    new Node\Expr\Exit_(new Node\Scalar\String_(""))
                )];
            }
    
            return new Node\Stmt\If_(
                $always_true_condition(),
                [
                    'stmts' => [new Node\Stmt\Nop()],
                    'else'  => new Node\Stmt\Else_($orelse),
                ]
            );
        };
    
        $nInsertions = (int) round(count($ast) / 3);
        for ($i = 0; $i < $nInsertions; $i++) {
            $pos = random_int($importCount, count($ast));
            array_splice($ast, $pos, 0, [$make_dummy_if(false)]);
        }
    
        $traverser = new NodeTraverser();
        $traverser->addVisitor(new class($make_dummy_if) extends NodeVisitorAbstract {
            private $make_dummy_if;
            public function __construct($make_dummy_if) { $this->make_dummy_if = $make_dummy_if; }
    
            public function enterNode(Node $node) {
                if ($node instanceof Node\Stmt\Function_ ||
                    $node instanceof Node\Stmt\For_ ||
                    $node instanceof Node\Stmt\Foreach_ ||
                    $node instanceof Node\Stmt\While_) {
                    array_unshift($node->stmts, ($this->make_dummy_if)(
                        $node instanceof Node\Stmt\Function_
                    ));
                }
            }
        });
        $ast = $traverser->traverse($ast);
    
        return $printer->prettyPrintFile($ast);
    }
}


// Get command-line arguments (excluding script name)
$arguments = array_slice($argv, 1);
$obfuscator = new Obfuscator();

// Read file
$file = $arguments[0];
$code = file_get_contents($file);

if ($arguments[2] === "y") {$code = $obfuscator->opaque_predicates($code);}
if ($arguments[3] === "y") {$code = $obfuscator->copy_methods($code);}
if ($arguments[4] === "y") {$code = $obfuscator->dead_code_insertion($code);}
if ($arguments[1] === "y") {$code = $obfuscator->rename($code);}

// Save obfuscated file
$outputFile = pathinfo($file, PATHINFO_DIRNAME) 
            . DIRECTORY_SEPARATOR 
            . pathinfo($file, PATHINFO_FILENAME) 
            . "-obf.php";
file_put_contents($outputFile, $code);