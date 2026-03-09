import os
import importlib.util
from colorama import Fore, Style

class ModuleLoader:
    def __init__(self):
        print("Starting up moduleLoader...")
    
    def load_modules(self, path, className, fileTypes=[".py"]):
        print("Searching for python modules in: " + path)
        self.modules = []

        for filename in os.listdir(path):
            for filetype in fileTypes:
                if filename.endswith(filetype):
                    lenght_of_extension = len(filetype)
                    module_name = filename[:-lenght_of_extension]
                    module_path = os.path.join(path, filename)

                    spec = importlib.util.spec_from_file_location(module_name, module_path)
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)

                    print(Fore.GREEN + "Module '" + module_name + "' loaded!" + Style.RESET_ALL)

                    Class = getattr(module, className)
                    obj = Class()
                    self.modules.append(obj)

        if len(self.modules) > 0:
            print(Fore.GREEN + "Found " + str(len(self.modules)) + " vaild modules" + Style.RESET_ALL)
            return self.modules
        else:
            print(Fore.RED + "No valid modules found..." + Style.RESET_ALL)