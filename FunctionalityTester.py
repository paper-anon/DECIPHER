from colorama import Fore, Style

class FunctionalityTester:
    def test_functionality(self, sample, expect_out):
        print(Fore.BLUE + sample.name + Style.RESET_ALL)
        for deobj in sample.de_objects:
            print("Deobfuscated by: " + Fore.BLUE + deobj.used_LLM + Style.RESET_ALL)
            if deobj.deobfuscated_content == None:
                deobj.still_functional = False
                print(Fore.RED + "Deobfuscated content was NONE, so not functional." + Style.RESET_ALL)
                continue

            print("Testing...")
            try:
                result = sample.adapter.run(deobj.deobfuscated_content)
            except:
                deobj.still_functional = False
                print(Fore.RED + "Deobfuscated content seems to have crashed." + Style.RESET_ALL)
                continue

            if expect_out == str(result):
                deobj.still_functional = True
                print("Result: " + Fore.GREEN + result + Style.RESET_ALL)
            elif str(result) == None or str(result) == "":
                deobj.still_functional = False
                print("Result: " + Fore.RED + "NONE" + Style.RESET_ALL)
            else:
                deobj.still_functional = False
                print("Result: " + Fore.RED + result + Style.RESET_ALL)

            print("Expected output: " + expect_out)
            print("------------------------------")