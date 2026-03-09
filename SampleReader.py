import os
import glob
from colorama import Fore, Style
import Sample

class SampleReader:
    def __init__(self):
        self.current_dir = os.getcwd()
    
    def read_samples(self, list_of_adapters):
        samples = []
        for adapter in list_of_adapters:
            files = glob.glob(self.current_dir + "/Code-Samples/OwnSamples/*." + adapter.fileEx)
            
            for file in files:
                with open(file, 'r', encoding='utf-8') as file:
                    content = file.read()
                    new_sample = Sample.sample(file.name, adapter, content)
                    samples.append(new_sample)
                    print(Fore.GREEN + "Successfully loaded: " + (file.name).split("/")[-1] + Style.RESET_ALL)
                    print("Path: " + new_sample.path)
                    print("File extension: " + new_sample.adapter.fileEx)
                    print("Content lenght: " + str(len(new_sample.content)))

        return samples