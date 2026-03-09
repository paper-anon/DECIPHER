<?php
require __DIR__ . '/vendor/autoload.php';

use PhpParser\Parser\Php7;
use PhpParser\Lexer\Emulative;
use PhpParser\NodeTraverser;
use PhpParser\NodeVisitorAbstract;
use PhpParser\Node;

if ($argc < 2) {
    echo "Usage: php count_advanced.php <path-to-php-file>\n";
    exit(1);
}

$filePath = $argv[1];
if (!file_exists($filePath)) {
    echo "File not found: $filePath\n";
    exit(1);
}

$code = file_get_contents($filePath);

$parser = new Php7(new Emulative());
try {
    $ast = $parser->parse($code);
} catch (PhpParser\Error $e) {
    echo "Parse error: ", $e->getMessage(), "\n";
    exit(1);
}

$weights = [
    'sequences' => 1,
    'if_statements' => 3,
    'switch_statements' => 4,
    'for_loops' => 7,
    'while_loops' => 8,
    'do_while_loops' => 7,
    'function_calls' => 7,
    'recursive_calls' => 11,
    'parallel_function_calls' => 15,
    'interrupt_function_handling' => 22
];

$counters = [
    'sequences' => 0,
    'if_statements' => 0,
    'switch_statements' => 0,
    'for_loops' => 0,
    'while_loops' => 0,
    'do_while_loops' => 0,
    'function_calls' => 0,
    'recursive_calls' => 0,
    'parallel_function_calls' => 0,
    'interrupt_function_handling' => 0
];

$data_objects = 0;
$currentFunction = null;
$currentClass = null;

$traverser = new NodeTraverser();
$traverser->addVisitor(new class($counters, $currentFunction, $currentClass, $data_objects) extends NodeVisitorAbstract {
    public $counters;
    public $currentFunction;
    public $currentClass;
    public $data_objects;

    public function __construct(&$counters, &$currentFunction, &$currentClass, &$data_objects) {
        $this->counters = &$counters;
        $this->currentFunction = &$currentFunction;
        $this->currentClass = &$currentClass;
        $this->data_objects = &$data_objects;
    }

    public function enterNode(Node $node) {
        if ($node instanceof Node\Stmt\Class_) {
            $this->currentClass = $node->name->name ?? null;
            $this->data_objects++;
        }
        if ($node instanceof Node\Expr\Assign) {
            $this->data_objects++;
        }

        if ($node instanceof Node\Stmt\Function_ || $node instanceof Node\Stmt\ClassMethod) {
            $funcName = $node->name->name ?? null;
            $this->currentFunction = $funcName;
            if ($this->currentClass && $node instanceof Node\Stmt\ClassMethod) {
                $this->currentFunction = $this->currentClass . '::' . $funcName;
            }

            if ($node->stmts && count($node->stmts) >= 2) $this->counters['sequences']++;
        }

        if ($node instanceof Node\Stmt\If_) $this->counters['if_statements']++;
        if ($node instanceof Node\Stmt\Switch_) $this->counters['switch_statements']++;
        if ($node instanceof Node\Stmt\For_) $this->counters['for_loops']++;
        if ($node instanceof Node\Stmt\While_) $this->counters['while_loops']++;
        if ($node instanceof Node\Stmt\Do_) $this->counters['do_while_loops']++;

        if ($node instanceof Node\Expr\FuncCall || $node instanceof Node\Expr\MethodCall) {
            $this->counters['function_calls']++;

            if ($node instanceof Node\Expr\FuncCall) {
                $calledName = $node->name instanceof Node\Name ? $node->name->toString() : null;
                if ($calledName && $calledName === $this->currentFunction) {
                    $this->counters['recursive_calls']++;
                }
            }
            if ($node instanceof Node\Expr\MethodCall) {
                $methodName = $node->name instanceof Node\Identifier ? $node->name->toString() : null;
                $currentMethod = $this->currentFunction ? explode('::', $this->currentFunction)[1] : null;
                if ($methodName && $methodName === $currentMethod) {
                    $this->counters['recursive_calls']++;
                }
            }

            $parallelFunctions = ['parallel\\run', 'pthreads\\run'];
            if ($node instanceof Node\Expr\FuncCall) {
                $calledName = $node->name instanceof Node\Name ? $node->name->toString() : null;
                if ($calledName && in_array(strtolower($calledName), $parallelFunctions)) {
                    $this->counters['parallel_function_calls']++;
                }
            }

            $interruptFunctions = ['register_shutdown_function', 'pcntl_signal'];
            if ($node instanceof Node\Expr\FuncCall) {
                $calledName = $node->name instanceof Node\Name ? $node->name->toString() : null;
                if ($calledName && in_array($calledName, $interruptFunctions)) {
                    $this->counters['interrupt_function_handling']++;
                }
            }
        }

        if (property_exists($node, 'stmts') && is_array($node->stmts) && count($node->stmts) >= 2) {
            $this->counters['sequences']++;
        }
    }

    public function leaveNode(Node $node) {
        if ($node instanceof Node\Stmt\Function_ || $node instanceof Node\Stmt\ClassMethod) {
            $this->currentFunction = null;
        }
        if ($node instanceof Node\Stmt\Class_) {
            $this->currentClass = null;
        }
    }
});

$traverser->traverse($ast);

$totalScore = 0;
foreach ($counters as $key => $count) {
    $weight = $weights[$key] ?? 1;
    $totalScore += $count * $weight;
}

$total_complexity = $totalScore * $data_objects;
echo "$total_complexity";