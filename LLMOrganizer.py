import os
import ModuleLoader
from colorama import Fore, Style
import asyncio
import copy

class LLMOrganizer:
    def __init__(self):
        print("Starting up LLMOrganizer...")
        self.current_dir = os.getcwd()
        self.apis = []
    
    def init_apis(self):
        files_dir = self.current_dir + "/LLMApis/"
        print("Searching for LLM APIs in: " + files_dir)

        ModLoader = ModuleLoader.ModuleLoader()
        self.apis = ModLoader.load_modules(files_dir, "LLMAPI")
        return self.apis

    def using_LLMs(self, input, temp, samples):
        print("Using llms...")
        results = None
        result = samples

        async def LLMCall():
            tasks = [LLM.deobfuscateSamples(input, temp, copy.deepcopy(samples)) for LLM in self.apis]
            return await asyncio.gather(*tasks)

        results = asyncio.run(LLMCall())

        if results != None:
            for async_result in results:
                for sample_result in async_result:
                    found_sample = next((sample for sample in samples if sample.name == sample_result.name), None)

                    for deobj in sample_result.de_objects:
                        if not any(deobj.used_LLM == found_deobj.used_LLM for found_deobj in found_sample.de_objects):
                            found_sample.add_Deob_Object(deobj.deobfuscated_content, deobj.used_LLM, deobj.complexity, deobj.still_functional, deobj.ticket)

        else:
            print(Fore.RED + "Error while calling for deobfuscation" + Style.RESET_ALL)


        return result