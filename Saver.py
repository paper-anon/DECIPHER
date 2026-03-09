import json
import Sample
from colorama import Fore, Style

class Saver:
    def save_objects(self, objects, filename, mode, config):
        print("Saving samples...")
        try:
            data = {
                "mode": mode.name,
                "objects": [entry.save_object() for entry in objects],
                "configuration" : config
            }
            with open(filename, "w") as f:
                json.dump(data, f, indent=4)

            print(Fore.GREEN + "Saving complete!" + Style.RESET_ALL)
        except Exception as e:
            print(Fore.RED + "Error while saving: " + str(e) + Style.RESET_ALL)


    def load_objects(self,filename, adapters):
        mode = None
        loaded_samples = None
        print("Loading samples...")

        try:
            with open(filename, "r") as f:
                data = json.load(f)
                mode = data["mode"]
                config = data["configuration"]
                loaded_samples = []

                # Manually creating the samples and deobfuscated objects (auto does not work for nested objects)
                for entry in data["objects"]:
                    sample = Sample.sample(entry.get("path"),next((adapter for adapter in adapters if adapter.name == entry.get("adapter", {}).get("name")), None),entry.get("content"),entry.get("obfuscated_content"),entry.get("normal_level"),entry.get("obfuscation_level"))

                    for deobj in entry.get("de_objects", []):
                        sample.add_Deob_Object(deobj.get("deobfuscated_content"),deobj.get("used_LLM"),deobj.get("complexity"),deobj.get("still_functional"),deobj.get("ticket"))

                    loaded_samples.append(sample)
            print(Fore.GREEN + "Loading complete!" + Style.RESET_ALL)
        except Exception as e:
            print(Fore.RED + "Error while loading: " + str(e) + Style.RESET_ALL)

        return mode, loaded_samples, config