import os
import ModuleLoader

class ModeInit:
    def __init__(self):
        print("Starting up ModeInit...")
        self.current_dir = os.getcwd()
    
    def init_modes(self):
        files_dir = self.current_dir + "/Modes/"
        print("Searching for modes in: " + files_dir)

        ModLoader = ModuleLoader.ModuleLoader()
        modes  = ModLoader.load_modules(files_dir, "Mode")
        return modes