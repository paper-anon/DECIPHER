import os
import ModuleLoader

class AdapterInit:
    def __init__(self):
        print("Starting up AdapterInit...")
        self.current_dir = os.getcwd()
    
    def init_adapters(self):
        files_dir = self.current_dir + "/LanguageAdapter/"
        print("Searching for language adapters in: " + files_dir)

        ModLoader = ModuleLoader.ModuleLoader()
        adapters = ModLoader.load_modules(files_dir, "Adapter")
        return adapters