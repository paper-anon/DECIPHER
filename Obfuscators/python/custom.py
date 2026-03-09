import ast
import random
import string
import sys

class Obfuscator:
    # To make sure the self generated names are not the same by accident
    iterator = 0

    # Generates the random names for deobfuscation
    def deobfuscate_name(self, prefix="", length=8):
        self.iterator += 1
        return prefix + ''.join(random.choices(string.ascii_uppercase, k=round(length / 2))) + str(self.iterator) + ''.join(random.choices(string.ascii_uppercase, k=round(length / 2)))

    # Generate names for new functions, classes etc.
    def random_name(self, prefix="", length=8):
        self.iterator += 1

        words = [
            "make", "build", "create", "init", "set", "get", "update", "delete", "check",
            "helper", "process", "task", "run", "load", "save", "data", "item", "object",
            "manager", "handler", "worker", "job", "engine", "module", "system", "value",
            "function", "class", "variable", "method", "identifier"
        ]

        parts = random.sample(words, k=random.choice([1, 2]))
        name = parts[0] + ''.join(word.capitalize() for word in parts[1:])

        return f"{prefix}{name}{self.iterator}"

    # Injects dead code into an existing program. This includes class definitions, function definitions and calls of the generated functions
    def dead_code_insertion(self, code):
        def make_random_function():
            func_name = self.random_name()
            arg_name = self.random_name()

            func = ast.FunctionDef(
                name=func_name,
                args=ast.arguments(
                    posonlyargs=[],
                    args=[ast.arg(arg=arg_name)],
                    kwonlyargs=[], kw_defaults=[],
                    defaults=[]
                ),
                body=[
                    ast.Return(
                        value=ast.BinOp(
                            left=ast.Name(id=arg_name, ctx=ast.Load()),
                            op=ast.Add(),
                            right=ast.Constant(value=random.randint(1, 100))
                        )
                    )
                ],
                decorator_list=[]
            )
            return func

        def make_random_class():
            class_name = self.random_name()

            attributes = []
            for _ in range(random.randint(1, 3)):
                attributes.append(
                    ast.Assign(
                        targets=[ast.Name(id=self.random_name(), ctx=ast.Store())],
                        value=ast.Constant(value=random.randint(1, 1000))
                    )
                )

            methods = []
            for i in range(random.randint(1, 3)):
                method = make_random_function()
                method.name = "method_" + method.name
                methods.append(method)

            class_node = ast.ClassDef(
                name=class_name,
                bases=[],
                keywords=[],
                body=attributes + methods,
                decorator_list=[]
            )
            return class_node

        # Classes, functions and function calls are randomly injected into the code
        def inject_random_code(target_code, n_classes=1, n_funcs=1):
            tree = ast.parse(target_code)

            for _ in range(n_classes):
                pos = random.randint(0, len(tree.body))
                tree.body.insert(pos, make_random_class())

            for _ in range(n_funcs):
                pos = random.randint(0, len(tree.body))
                func = make_random_function()
                tree.body.insert(pos, func)

                call_node = ast.Expr(
                    value=ast.Call(
                        func=ast.Name(id=func.name, ctx=ast.Load()),
                        args=[ast.Constant(value=random.randint(1, 1000))],
                        keywords=[]
                    )
                )

                # One random inserted function call for each generated function definition
                start = pos + len(func.body)
                end = len(tree.body)
                index = random.randint(start, end) if start <= end else end
                tree.body.insert(index, call_node)

            return ast.unparse(ast.fix_missing_locations(tree))

        length = len((ast.parse(code)).body)
        return inject_random_code(code, round(length / 3), round(length / 3))

    # Renaming all classes, functions and variables. To prevent errors nothing what is not defined in the script is renamed (like build in functions etc.)
    def rename(self, code):
        name_map = {}
        user_names = []

        def is_dunder(name):
            return name.startswith("__") and name.endswith("__")

        # Collect user defined names
        def get_user_defined(tree):
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if not is_dunder(node.name):
                        user_names.append(node.name)

                elif isinstance(node, ast.FunctionDef):
                    if not is_dunder(node.name):
                        user_names.append(node.name)

                elif isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            user_names.append(target.id)

        def get_new_name(old_name):
            if is_dunder(old_name):
                return old_name
            if old_name in name_map:
                return name_map[old_name]
            if old_name not in user_names:
                return old_name
            new_name = self.deobfuscate_name()
            name_map[old_name] = new_name
            return new_name

        def rename_identifiers(tree):
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    if not is_dunder(node.name):
                        node.name = get_new_name(node.name)

                elif isinstance(node, ast.ClassDef):
                    if not is_dunder(node.name):
                        node.name = get_new_name(node.name)

                elif isinstance(node, ast.arg):
                    node.arg = get_new_name(node.arg)

                elif isinstance(node, ast.Name):
                    if isinstance(node.ctx, (ast.Store, ast.Load)):
                        node.id = get_new_name(node.id)

                elif isinstance(node, ast.Attribute):
                    # Rename method/attribute access like obj.apply -> obj.<new>
                    node.attr = get_new_name(node.attr)

            return tree

        def rename_all(code):
            tree = ast.parse(code)
            get_user_defined(tree)
            tree = rename_identifiers(tree)
            ast.fix_missing_locations(tree)
            return ast.unparse(tree)

        return rename_all(code)

    # Copy methods wich are called multiple times. Only function calls is not renamed, the others are renamed and the function defintion is copied
    def copy_methods(self, code):
        tree = ast.parse(code)
        func_defs = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
        called_funcs = set()

        def collect_calls(node):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                called_funcs.add(node.func.id)
            for child in ast.iter_child_nodes(node):
                collect_calls(child)
        collect_calls(tree)
        used_funcs = called_funcs & set(func_defs.keys())

        first_encounter = {}
        for func in used_funcs:
            first_encounter[func] = True


        name_mapping = {}
        def replace_calls(node):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                fname = node.func.id
                if fname in used_funcs:
                    if first_encounter[fname] == False:
                        node.func.id = self.random_name()
                        name_mapping[node.func.id] = fname
                    else:
                        first_encounter[fname] = False
            for child in ast.iter_child_nodes(node):
                replace_calls(child)
        replace_calls(tree)


        import_count = 0
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                import_count += 1
            else:
                break

        new_funcs = []
        for fname in name_mapping:
            orig = func_defs[name_mapping[fname]]
            new_func = ast.FunctionDef(
                name=fname,
                args=orig.args,
                body=orig.body,
                decorator_list=orig.decorator_list,
                returns=orig.returns,
                type_comment=orig.type_comment,
            )
            new_funcs.append(new_func)

        tree.body[import_count:import_count] = new_funcs
        ast.fix_missing_locations(tree)
        return ast.unparse(tree)

    # Adds always true if-statements. To "change" the control flow, the else conditions return or exit the program or function
    def opaque_predicates(self, code):
        tree = ast.parse(code)

        import_node = ast.Import(names=[ast.alias(name="sys", asname=None)])
        tree.body.insert(0, import_node)

        import_count = 0
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                import_count += 1
            else:
                break

        def random_constant_expr():
            a = random.randint(1, 20)
            b = random.randint(1, 20)
            op = random.choice([ast.Add(), ast.Sub(), ast.Mult()])
            return ast.fix_missing_locations(ast.BinOp(left=ast.Constant(a), op=op, right=ast.Constant(b)))


        def always_true_condition():
            left = random_constant_expr()
            right = ast.Constant(value=eval(compile(ast.Expression(left), '<ast>', 'eval')))
            return ast.Compare(left=left, ops=[ast.Eq()], comparators=[right])


        def random_expr():
            a, b = random.randint(1, 100), random.randint(1, 100)
            op = random.choice([ast.Add(), ast.Sub(), ast.Mult()])
            return ast.BinOp(left=ast.Constant(a), op=op, right=ast.Constant(b))

        def make_dummy_if(inside_function=False):
            if inside_function:
                orelse = [ast.Return(value=random_expr())]
            else:
                orelse = [ast.Expr(value=ast.Call(func=ast.Attribute(value=ast.Name(id='sys', ctx=ast.Load()), attr='exit', ctx=ast.Load()), args=[], keywords=[]))]
            return ast.If(
                test=always_true_condition(),
                body=[ast.Pass()],
                orelse=orelse
            )


        for x in range(round(len(tree.body) / 3)):
            tree.body.insert(random.randint(import_count, len(tree.body)), make_dummy_if(inside_function=False))


        def insert_dummy_if_in_body(body, inside_function):
            body.insert(0, make_dummy_if(inside_function))


        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                insert_dummy_if_in_body(node.body, inside_function=True)
            elif isinstance(node, (ast.For, ast.While)):
                insert_dummy_if_in_body(node.body, inside_function=False)


        ast.fix_missing_locations(tree)
        return ast.unparse(tree)


# Main
arguments = sys.argv[1:]
obfuscator = Obfuscator()

# Open the file
file = arguments[0]
code = ""
with open(file, 'r', encoding="utf-8-sig") as f:
    code = f.read()

if arguments[2] == "y":
    code = obfuscator.opaque_predicates(code)

if arguments[3] == "y":
    code = obfuscator.copy_methods(code)

if arguments[4] == "y":
    code = obfuscator.dead_code_insertion(code)

if arguments[1] == "y":
    code = obfuscator.rename(code)


with open((str(file.split(".")[0]) + "-obf.py"), "w") as f:
    f.write(code)