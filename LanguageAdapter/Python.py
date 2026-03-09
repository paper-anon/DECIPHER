import prerequisite
import os
import subprocess
from colorama import Fore, Style
import ast
import tempfile

class Adapter:
    def __init__(self):
        self.name = "python"
        self.fileEx = "py"
        self.prerequisites = []
        current_dir = os.getcwd()
        self.ob_path = current_dir + "/Obfuscators/python/custom.py"

        for pre in self.prerequisites:
            if not prerequisite.is_package_installed():
                break

    def obfuscate(self, path, ob_tec):
        print("Obfuscating sample...")
        output = ""

        self.deadcode = "n"
        if ob_tec.get("Dead-Code Insertion") == 1:
            self.deadcode = "y"
        self.copy_methods = "n"
        if ob_tec.get("Method copying") == 1:
            self.copy_methods = "y"
        self.renaming = "n"
        if ob_tec.get("Renaming") == 1:
            self.renaming = "y"
        self.opaque_predicates = "n"
        if ob_tec.get("Opaque predicates") == 1:
            self.opaque_predicates = "y"

        try:
            subprocess.run(["python3", self.ob_path, path, self.renaming, self.opaque_predicates, self.copy_methods, self.deadcode ])
            directory_path = os.path.dirname(path)
            filename = (path.split("/")[-1]).split(".")[-2]
            file_extension = "." + (path.split("/")[-1]).split(".")[-1]
            obfuscated_file_name = directory_path + "/" + filename + "-obf" + file_extension

            with open(obfuscated_file_name, "r") as file:
                output = file.read()

            os.remove(obfuscated_file_name)
            print(Fore.GREEN + "Obfuscation successful!" + Style.RESET_ALL)
            return output
        except Exception as e:
            print(Fore.RED + str(e) + Style.RESET_ALL)
            return None

    def measure_code_complexity(self, content):
        def ast_measure():
            print(Fore.BLUE + "Measuring cognitive complexity for python..." + Style.RESET_ALL)
            if content == None:
                raise ValueError('Content was None!')
            
            operational_complexity = 0
            architectural_complexity = 0
            sequences = 0
            if_statements = 0
            switch_statements = 0
            for_loops = 0
            while_loops = 0
            function_calls = 0
            recursive_calls = 0
            parallel_function_calls = 0
            interrupt_function_handling = 0
            
            ast_tree = ast.parse(content.replace("\ufeff", "")) # replacing Byte Order Mark (BOM) (ast.parse cant parse it)

            # Instead of trying to get the func Call name only via ast.Name also the ast.Attribute is checked if the function is call via an object (like obj.doSomething())
            def get_function_name(call_node):
                if isinstance(call_node.func, ast.Name):
                    return call_node.func.id
                elif isinstance(call_node.func, ast.Attribute):
                    return call_node.func.attr
                else:
                    raise ValueError('This node does not have any nameing values!')
                

            def count_sequences(tree: ast.AST):
                seq_count = 0

                def count_block_seqs(statements):
                    nonlocal seq_count
                    if isinstance(statements, list) and len(statements) > 1:
                        seq_count += len(statements) - 1

                class SequenceVisitor(ast.NodeVisitor):
                    def visit(self, node):
                        for attr_name in ['body', 'orelse', 'finalbody']:
                            statements = getattr(node, attr_name, None)
                            count_block_seqs(statements)

                        if isinstance(node, ast.Try):
                            for handler in node.handlers:
                                count_block_seqs(handler.body)

                        super().visit(node)

                SequenceVisitor().visit(tree)
                return seq_count
            
            sequences = count_sequences(ast_tree)
            operational_complexity += sequences
            print("Found " + str(sequences) + " python sequential structure/s")
            
            for node in ast.walk(ast_tree):
                if isinstance(node, (ast.ClassDef, ast.Assign)):
                    architectural_complexity += 1 # Count python data objects
                elif isinstance(node, ast.If):
                    is_switch = False
                    for subnode in node.orelse:
                        if isinstance(subnode, ast.If): #If there is another if statement in the if subnodes it's an elif (and so a switch)
                            switch_statements += 1
                            operational_complexity += 4
                            is_switch = True

                    if is_switch:
                        continue
                    if_statements += 1 # If there is no elif statement found for an if statement, its a normal one
                    operational_complexity += 3
                elif isinstance(node, ast.For):
                    for_loops += 1
                    operational_complexity += 7
                elif isinstance(node, ast.While):
                    while_loops += 1
                    operational_complexity += 8
                elif isinstance(node, ast.Call):
                    function_calls += 1
                    operational_complexity += 7

                    if isinstance(node.func, ast.Attribute)and isinstance(node.func.value, ast.Name) and node.func.value.id == "signal":
                        if node.func.attr == "signal":
                            interrupt_function_handling += 1
                            operational_complexity += 22
                elif isinstance(node, ast.FunctionDef):
                    func_name = node.name

                    for subnode in ast.walk(node):
                        if isinstance(subnode, ast.Call):
                            if get_function_name(subnode) == func_name:
                                recursive_calls += 1
                                operational_complexity += 11

                elif isinstance(node, ast.AsyncFunctionDef):
                    for subnode in ast.walk(node):
                        if isinstance(subnode, ast.Await):
                            parallel_function_calls += 1
                            operational_complexity += 15

            print("Found " + str(architectural_complexity) + " python data object/s")
            print("Found " + str(if_statements) + " python if statement/s")
            print("Found " + str(switch_statements) + " python switch-like statement/s")
            print("Found " + str(for_loops) + " python For loop/s")

            # Do while do not exist nativly in python
            # So they aren't measured

            print("Found " + str(while_loops) + " python While loop/s")
            print("Found " + str(function_calls) + " python function call/s")
            print("Found " + str(recursive_calls) + " python recursive function call/s")
            print("Found " + str(parallel_function_calls) + " python async function call/s")
            print("Found " + str(interrupt_function_handling) + " python interrupt function handling/s")
            print("-> Level of operational complexity: " + str(operational_complexity))
            print("-> Level of architectural complexity: " + str(architectural_complexity))

            # Return the cognitive complexity 
            if operational_complexity == 0 or architectural_complexity == 0:
                raise ValueError('Either operational complexity or architectural complexity is stated as zero (not possible)!')
            
            complexity = operational_complexity * architectural_complexity
            print(Fore.GREEN + "-> " + str(complexity) + Style.RESET_ALL)
            return complexity
        
        try:
            return ast_measure()
        except Exception as e:
            print(Fore.RED + str(e) + Style.RESET_ALL)
            print(Fore.RED + "-> None" + Style.RESET_ALL)
            return None

    def run(self, content):
        print("Running sample...")
        if content == None:
            return "Content was None!"
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=self.fileEx, mode='w', encoding='utf-8') as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        result = subprocess.run(["python3", tmp_path], capture_output=True, text=True)
        os.remove(tmp_path)
        print(Fore.GREEN + "Run complete" + Style.RESET_ALL)
        return (result.stdout).strip()