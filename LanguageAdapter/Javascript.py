import prerequisite
from colorama import Fore, Style
import subprocess
import tempfile
import os

class Adapter:
    def __init__(self):
        self.name = "javascript"
        self.fileEx = "js"
        self.prerequisites = []
        current_dir = os.getcwd()
        self.ob_path = current_dir + "/Obfuscators/javascript/custom.js"

        for pre in self.prerequisites:
            if not prerequisite.is_package_installed():
                break

    def obfuscate(self, path, ob_tec):
        print("Using JavaScript obfuscator for obfuscation of sample...")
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
            subprocess.run(["node", self.ob_path, path, self.renaming, self.opaque_predicates, self.copy_methods, self.deadcode ])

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
            os.remove(obfuscated_file_name)
            print(Fore.RED + str(e) + Style.RESET_ALL)
            return None

    def measure_code_complexity(self, content):
        print(Fore.BLUE + "Measuring cognitive complexity for javascript..." + Style.RESET_ALL)
        if content == None:
            raise ValueError('Content was None!')

        print("Creating tmp file...")
        # Create a temporary JS file for transmit the input content (to long for args)
        with tempfile.NamedTemporaryFile(delete=False, suffix=self.fileEx, mode='w', encoding='utf-8') as tmp:
            tmp.write(content)
            tmp_path = tmp.name


        try:        
            print("Calling subprocess for complexity measurement...")
            result = subprocess.run(
                ["node", str(os.getcwd()) + "/LanguageAdapter/Javascript.js", tmp_path],
                capture_output=True,
                text=True
            )

            if result.returncode != 0:
                print("JS Error:", result.stderr)
                raise ValueError('Crashed')

            print("Received answer!")
            os.remove(tmp_path)
            complexity = result.stdout.strip()
            print(Fore.GREEN + "-> " + complexity + Style.RESET_ALL)
            if(complexity == 0):
                raise ValueError('Either operational complexity or architectural complexity is stated as zero (not possible)!')
            return int(complexity)
        except Exception as e:
            print(Fore.RED + str(e) + Style.RESET_ALL)
            os.remove(tmp_path)
            print(Fore.RED + "-> None" + Style.RESET_ALL)
            return None

    def run(self, content):
        print("Running sample...")
        if content == None:
            return "Content was None!"
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=self.fileEx, mode='w', encoding='utf-8') as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        result = subprocess.run(["node", tmp_path], capture_output=True, text=True)
        os.remove(tmp_path)
        print(Fore.GREEN + "Run complete" + Style.RESET_ALL)
        return (result.stdout).strip()