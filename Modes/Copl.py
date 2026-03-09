from tkinter import *
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import statistics
from colorama import Fore, Style

class Mode:
    def __init__(self):
        self.name = "Comparison of programming languages"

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
        samples = LLMOrg.using_LLMs("Deobfuscate the code following this prompt. Be as clear as possible and just return the deobfuscated code. No explanations except of comments. It's important to get the code as short and simple as possible, while keeping the functionallity intact.", llm_temperature, samples)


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


        print("Measure level of cognitive complexity of deobfuscated code...")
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
        endscreen.resizable(True, False)
        Label(endscreen, text="Overall samples: "+ str(len(samples)), font=("Courier", 14), fg="blue").pack(padx=10)

        # The container for the charts
        container = Frame(endscreen)
        container.pack(fill=BOTH, expand=True)
        canvas = Canvas(container)
        scrollbar = Scrollbar(container, orient=VERTICAL, command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=RIGHT, fill=Y)
        canvas.pack(side=LEFT, fill=BOTH, expand=True)
        scrollable_frame = Frame(canvas)
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

        def on_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        scrollable_frame.bind("<Configure>", on_configure)

        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", on_mousewheel)
        charts_per_row = 3
        row = 0
        col = 0

        # The results
        goodresults = {}
        badresults = {}
        not_functional = {}
        changerate_to_obf = {}
        changerate_to_original = {}
        pending = {}
        for sample in samples:
            if sample.adapter.name not in goodresults:
                goodresults[str(sample.adapter.name)] = 0

            if sample.adapter.name not in badresults:
                badresults[str(sample.adapter.name)] = 0

            if sample.adapter.name not in not_functional:
                not_functional[str(sample.adapter.name)] = 0

            if sample.adapter.name not in pending:
                pending[str(sample.adapter.name)] = 0

            if sample.adapter.name not in changerate_to_obf:
                changerate_to_obf[str(sample.adapter.name)] = []

            if sample.adapter.name not in changerate_to_original:
                changerate_to_original[str(sample.adapter.name)] = []


            for deob in sample.de_objects:
                if deob.complexity != None:
                    if deob.complexity < sample.obfuscation_level and deob.still_functional == True:
                        goodresults[str(sample.adapter.name)] += 1
                        changerate_to_obf[str(sample.adapter.name)].append(deob.complexity / sample.obfuscation_level)
                        changerate_to_original[str(sample.adapter.name)].append(deob.complexity / sample.normal_level)
                    elif deob.complexity >= sample.obfuscation_level and deob.still_functional == True:
                        badresults[str(sample.adapter.name)] += 1
                        changerate_to_obf[str(sample.adapter.name)].append(deob.complexity / sample.obfuscation_level)
                        changerate_to_original[str(sample.adapter.name)].append(deob.complexity / sample.normal_level)
                    else:
                        not_functional[str(sample.adapter.name)] += 1
                else:
                    pending[str(sample.adapter.name)] += 1

        languages = list({sample.adapter.name for sample in samples})

        # For every programming language a chart is created
        for lang in languages:
            item_frame = Frame(scrollable_frame, bd=2, relief=RIDGE, padx=5, pady=5)
            item_frame.grid(row=row, column=col, padx=10, pady=10)
            Label(item_frame, text=str(lang), font=("Arial", 12)).pack()


            fig, ax = plt.subplots(figsize=(2, 2))
            wedges, texts, autotexts = ax.pie(
                [goodresults[lang], badresults[lang], not_functional[lang], pending[lang]],
                autopct='%1.1f%%'
            )
            ax.axis('equal')

            ax.legend(
                wedges,
                ["Lowered cognitive complexity", "No improvement", "Not functional (but complexity avaiable)", "No complexity avaiable (pending or crashed)"],
                loc="lower center",
                bbox_to_anchor=(0.5, -0.2),
                fontsize=6,
                frameon=False
            )

            chart = FigureCanvasTkAgg(fig, master=item_frame)
            chart.draw()
            chart.get_tk_widget().pack()

            Label(
                item_frame,
                text=f"Total deobfuscated by llms: {goodresults[lang] + badresults[lang] + not_functional[lang]}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"Lowered cognitive complexity: {goodresults[lang]}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"No improvement: {badresults[lang]}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"Not functional: {not_functional[lang]}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"Success rate: {goodresults[lang] / (goodresults[lang] + badresults[lang] + not_functional[lang]) * 100:.1f}%",
                font=("Arial", 10)
            ).pack()

            if len(changerate_to_obf[lang]) > 0:
                Label(
                    item_frame,
                    text=f"Average functional comparison to obfuscation: {(sum(changerate_to_obf[lang]) / len(changerate_to_obf[lang])) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

                Label(
                    item_frame,
                    text=f"Median functional comparison to obfuscation: {(statistics.median(changerate_to_obf[lang])) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            if len(changerate_to_original[lang]) > 0:
                Label(
                    item_frame,
                    text=f"Average functional comparison to original code: {(sum(changerate_to_original[lang]) / len(changerate_to_original[lang])) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

                Label(
                    item_frame,
                    text=f"Median functional comparison to original code: {(statistics.median(changerate_to_original[lang])) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            Label(
                item_frame,
                text=f"No complexity avaiable (pending or crashed): {pending[lang]}",
                font=("Arial", 10)
            ).pack()

            col += 1
            if col >= charts_per_row:
                col = 0
                row += 1