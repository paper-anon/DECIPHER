from tkinter import *
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import statistics
from colorama import Fore, Style


class Mode:
    def __init__(self):
        self.name = "Comparison of obfuscation techniques"

    def calculate(self, samples, ob_tec, LLMOrg, FTester, expected_out, llm_temperature):
        print(Fore.BLUE + self.name + Style.RESET_ALL)
        print("Measure level of cognitive complexity of original code...")
        for sample in samples:
            print("-> " + sample.name)
            sample.normal_level = sample.adapter.measure_code_complexity(sample.content)
            if (sample.normal_level == None):
                raise ValueError('Error while measuring complexity of original code')
            print("-----------------")


        print("Obfuscating samples...")
        for sample in samples:
            print("-> " + sample.name)
            sample.obfuscated_content = sample.adapter.obfuscate(sample.path, ob_tec)
            if (sample.obfuscated_content == None):
                raise ValueError('Error while obfuscating samples')
            print("-----------------")


        print("Measure level of cognitive complexity of obfuscated code...")
        for sample in samples:
            print("-> " + sample.name)
            sample.obfuscation_level = sample.adapter.measure_code_complexity(sample.obfuscated_content)
            if (sample.obfuscated_content == None):
                raise ValueError('Error while measuring complexity of obfuscated code')
            print("-----------------")


        print("Calling LLMs...")
        samples = LLMOrg.using_LLMs("Deobfuscate the code following this prompt. Be as clear as possible and JUST return the deobfuscated code. No explanations except of comments. It's important to get the code as short and simple as possible, while keeping the functionallity intact.", llm_temperature, samples)


        print("Compare functionality fingerprint...")
        for sample in samples:
            print("-> " + sample.name)
            FTester.test_functionality(sample, expected_out)
            print("-----------------")


        print("Measure level of cognitive complexity of deobfuscated code...")
        for sample in samples:
            print("-> " + sample.name)
            for deobobj in sample.de_objects:
                if deobobj.deobfuscated_content != None:
                    deobobj.complexity = sample.adapter.measure_code_complexity(deobobj.deobfuscated_content)
                    print(Fore.GREEN + "-> " + str(deobobj.complexity) + Style.RESET_ALL)
            print("-----------------")
                
                
        print("Ending calculation...")
        return samples

    def endscreen(self, window, samples, FTester, expected_out, obf_tec, llm_temperature):
        print("-------------------------------------------------------------------------")
        print(Fore.BLUE + "Endscreen for: " + self.name + Style.RESET_ALL)
        print("Compare functionality fingerprint...")
        for sample in samples:
            print("-> " + sample.name)
            FTester.test_functionality(sample, expected_out)
            print("-----------------")

        print("Updating level of cognitive complexity of deobfuscated code...")
        for sample in samples:
            print("-> " + sample.name)
            for deobobj in sample.de_objects:
                if deobobj.deobfuscated_content != None and deobobj.complexity == None:
                    deobobj.complexity = sample.adapter.measure_code_complexity(deobobj.deobfuscated_content)
                    print(Fore.GREEN + "-> " + str(deobobj.complexity) + Style.RESET_ALL)
            print("-----------------")
                    
        endscreen = Toplevel(window)
        endscreen.title("Endscreen: " + self.name)
        endscreen.geometry("900x700")
        endscreen.resizable(False, False)
        Label(endscreen, text="Overall samples: "+ str(len(samples)), font=("Courier", 14), fg="blue").pack(padx=10)

        goodresults = 0
        badresults = 0
        not_functional = 0
        changerate = []
        changerate_to_original = []
        pending = 0

        for sample in samples:
            for deob in sample.de_objects:
                if deob.complexity != None:
                    if deob.complexity < sample.obfuscation_level and deob.still_functional == True:
                        goodresults += 1
                        changerate.append(deob.complexity / sample.obfuscation_level)
                        changerate_to_original.append(deob.complexity / sample.normal_level)
                    elif deob.complexity >= sample.obfuscation_level and deob.still_functional == True:
                        badresults += 1
                        changerate.append(deob.complexity / sample.obfuscation_level)
                        changerate_to_original.append(deob.complexity / sample.normal_level)
                    else:
                        not_functional += 1
                else:
                    pending += 1

        ob_only_lis = [key for key, value in obf_tec.items() if value == 1]
        Label(endscreen, text=" | ".join(ob_only_lis), font=("Arial", 12)).pack()

        # Only one chart is created for the used obfuscation techniques. To compare multiple techniques you have to run multiple times
        fig, ax = plt.subplots(figsize=(4, 4))
        wedges, texts, autotexts = ax.pie(
            [goodresults, badresults, not_functional, pending],
            autopct='%1.1f%%'
        )
        ax.axis('equal')

        ax.legend(
            wedges,
            ["Lowered cognitive complexity", "No improvement", "Not functional (but complexity avaiable)", "No complexity avaiable (pending or crashed)"],
            loc="lower center",
            bbox_to_anchor=(0.5, -0.15),
            fontsize=6,
            frameon=False
        )

        chart = FigureCanvasTkAgg(fig, master=endscreen)
        chart.draw()
        chart.get_tk_widget().pack()

        Label(
            endscreen,
            text=f"Total deobfuscated by llms: {goodresults + badresults + not_functional}",
            font=("Arial", 10)
        ).pack()

        Label(
            endscreen,
            text=f"Lowered cognitive complexity: {goodresults}",
            font=("Arial", 10)
        ).pack()

        Label(
            endscreen,
            text=f"No improvement: {badresults}",
            font=("Arial", 10)
        ).pack()

        Label(
            endscreen,
            text=f"Not functional: {not_functional}",
            font=("Arial", 10)
        ).pack()

        Label(
            endscreen,
            text=f"Success rate: {goodresults / (goodresults + badresults + not_functional) * 100:.1f}%",
            font=("Arial", 10)
        ).pack()

        if len(changerate) > 0:
            Label(
                endscreen,
                text=f"Average functional comparison to obfuscation: {(sum(changerate) / len(changerate)) * 100:.1f}%",
                font=("Arial", 10)
            ).pack()

            Label(
                endscreen,
                text=f"Median functional comparison to obfuscation: {(statistics.median(changerate)) * 100:.1f}%",
                font=("Arial", 10)
            ).pack()

        if len(changerate_to_original) > 0:
            Label(
                endscreen,
                text=f"Average functional comparison to original code: {(sum(changerate_to_original) / len(changerate_to_original)) * 100:.1f}%",
                font=("Arial", 10)
            ).pack()

            Label(
                endscreen,
                text=f"Median functional comparison to original code: {(statistics.median(changerate_to_original)) * 100:.1f}%",
                font=("Arial", 10)
            ).pack()

        Label(
            endscreen,
            text=f"No complexity avaiable (pending or crashed): {pending}",
            font=("Arial", 10)
        ).pack()