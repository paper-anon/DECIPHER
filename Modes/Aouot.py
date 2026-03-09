from tkinter import *
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from colorama import Fore, Style

class Mode:
    def __init__(self):
        self.name = "Analysis of used obfuscation techniques"

    def measure_precision(self, samples, ob_tec):
        for sample in samples:
            print("-> " + sample.name)
            for deobj in sample.de_objects:
                if deobj.deobfuscated_content == None:
                    deobj.complexity = None
                    continue

                print(Fore.BLUE + sample.name + Style.RESET_ALL)
                print("Deobfuscated by: " + deobj.used_LLM)
                guessedObTech = [item.strip() for item in deobj.deobfuscated_content.split("|")]
                print("Guessed techs: " + ", ".join(guessedObTech))
                print("------------------------------------------")

                true_positive = {}
                false_positive = {}
                true_negative = {}
                false_negative = {}

                ob_only_lis = [key for key, value in ob_tec.items() if value == 1]
                ob_only_lis_inverted = [key for key, value in ob_tec.items() if value == 0]

                for obtec in ob_only_lis + ob_only_lis_inverted:
                    true_positive[obtec] = 0
                    false_positive[obtec] = 0
                    false_negative[obtec] = 0
                    true_negative[obtec] = 0

                for gutech in guessedObTech:
                    if gutech in ob_only_lis:
                        true_positive[gutech] += 1
                    else:
                        if gutech not in false_positive:
                            false_positive[gutech] = 0
                        false_positive[gutech] += 1

                for obtec in ob_only_lis:
                    if obtec not in guessedObTech:
                        false_negative[obtec] += 1

                for obtec in ob_only_lis_inverted:
                    if obtec not in guessedObTech:
                        true_negative[obtec] += 1

                deobj.complexity = {"true_positive": true_positive, "false_positive": false_positive, "true_negative": true_negative, "false_negative": false_negative}
            print("-----------------")
        
        return samples

    def calculate(self, samples, ob_tec, LLMOrg, FTester, expected_out, llm_temperature):
        print(Fore.BLUE + self.name + Style.RESET_ALL)
        print("Obfuscating samples...")
        for sample in samples:
            print("-> " + sample.name)
            sample.obfuscated_content = sample.adapter.obfuscate(sample.path, ob_tec)
            if (sample.obfuscated_content == None):
                raise ValueError('Error while obfuscating samples')
            print("-----------------")
            
        print("Calling LLMs...")
        samples = LLMOrg.using_LLMs("Name the used obfuscation techniques in this obfuscated code from following possible used techniques: " + ", ".join(ob_tec.keys()) + ". Only name the techniques exactly how they are given to you and seperate them by the \"|\" char. No intro like 'Here are the techniques'!'", llm_temperature, samples)

        samples = self.measure_precision(samples, ob_tec)

        print("Ending calculation...")
        return samples


    def endscreen(self, window, samples, FTester, expected_out, ob_tec, llm_temperature):
        print("-------------------------------------------------------------------------")
        print(Fore.BLUE + "Endscreen for: " + self.name + Style.RESET_ALL)
        endscreen = Toplevel(window)
        endscreen.title("Endscreen: " + self.name)
        endscreen.geometry("900x700")
        endscreen.resizable(True, True)

        Label(endscreen, text="Overall samples: "+ str(len(samples)), font=("Courier", 14), fg="blue").pack(padx=10)

        def create_scrollable_frame(parent):
            container = Frame(parent)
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

            return scrollable_frame

        top_frame = Frame(endscreen)
        top_frame.pack(fill=BOTH, expand=True)
        bottom_frame = Frame(endscreen)
        bottom_frame.pack(fill=BOTH, expand=True)
        top_scrollable = create_scrollable_frame(top_frame)
        bottom_scrollable = create_scrollable_frame(bottom_frame)
        charts_per_row = 3
        row = 0
        col = 0

        # Check the updates
        samples = self.measure_precision(samples, ob_tec)


        used_llms = {}
        true_positive = {}
        false_positive = {}
        false_negative = {}
        true_negative = {}
        for sample in samples:
            print("-> " + sample.name)
            for deob in sample.de_objects:
                if deob.used_LLM not in used_llms:
                    used_llms[str(deob.used_LLM)] = {"true_positive": 0, "false_positive": 0, "false_negative": 0, "true_negative": 0, "failed": 0}

                if deob.complexity == None:
                    used_llms[str(deob.used_LLM)]["failed"] += 1
                    break

                print(Fore.BLUE + sample.name + Style.RESET_ALL)
                print("Deobfuscated by: " + deob.used_LLM)
                guessedObTech = [item.strip() for item in deob.deobfuscated_content.split("|")]
                print("Guessed techs: " + ", ".join(guessedObTech))
                print("------------------------------------------")

                for used_technique in deob.complexity["true_positive"]:
                    used_llms[str(deob.used_LLM)]["true_positive"] += deob.complexity["true_positive"][used_technique]
                    if used_technique not in true_positive:
                        true_positive[used_technique] = 0

                    if deob.complexity["true_positive"][used_technique] > 0:
                        true_positive[used_technique] += deob.complexity["true_positive"][used_technique]

                for used_technique in deob.complexity["false_positive"]:
                    used_llms[str(deob.used_LLM)]["false_positive"] += deob.complexity["false_positive"][used_technique]
                    if used_technique not in false_positive:
                        false_positive[used_technique] = 0

                    if deob.complexity["false_positive"][used_technique] > 0:
                        false_positive[used_technique] += deob.complexity["false_positive"][used_technique]

                for used_technique in deob.complexity["false_negative"]:
                    used_llms[str(deob.used_LLM)]["false_negative"] += deob.complexity["false_negative"][used_technique]
                    if used_technique not in false_negative:
                        false_negative[used_technique] = 0

                    if deob.complexity["false_negative"][used_technique] > 0:
                        false_negative[used_technique] += deob.complexity["false_negative"][used_technique]


                for used_technique in deob.complexity["true_negative"]:
                    used_llms[str(deob.used_LLM)]["true_negative"] += deob.complexity["true_negative"][used_technique]
                    if used_technique not in true_negative:
                        true_negative[used_technique] = 0

                    if deob.complexity["true_negative"][used_technique] > 0:
                        true_negative[used_technique] += deob.complexity["true_negative"][used_technique]
            print("-----------------")


        # Top Screen -------------------------------------------------------------------------------------------------------------
        print(Fore.BLUE + "Creating top screen..." + Style.RESET_ALL)
        llms = list(used_llms.keys())
        for llm in llms:
            item_frame = Frame(top_scrollable, bd=2, relief=RIDGE, padx=5, pady=5)
            item_frame.grid(row=row, column=col, padx=10, pady=10)
            Label(item_frame, text=str(llm), font=("Arial", 12)).pack()

            fig, ax = plt.subplots(figsize=(2, 2))
            wedges, texts, autotexts = ax.pie(
                [used_llms[llm]["true_positive"], used_llms[llm]["false_positive"], used_llms[llm]["true_negative"], used_llms[llm]["false_negative"], used_llms[llm]["failed"]],
                autopct='%1.1f%%'
            )
            ax.axis('equal')

            ax.legend(
                wedges,
                ["True positive", "False positive", "True negative", "False negative", "Pending"],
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
                text=f"True positive: {used_llms[llm]['true_positive']}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"False positive: {used_llms[llm]['false_positive']}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"True negative: {used_llms[llm]['true_negative']}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"False negative: {used_llms[llm]['false_negative']}",
                font=("Arial", 10)
            ).pack()

            
            if used_llms[llm]['true_positive'] + used_llms[llm]['false_positive'] + used_llms[llm]['true_negative'] + used_llms[llm]['false_negative'] != 0:
                Label(
                    item_frame,
                    text=f"Accuracy: {(used_llms[llm]['true_positive'] + used_llms[llm]['true_negative']) / (used_llms[llm]['true_positive'] + used_llms[llm]['false_positive'] + used_llms[llm]['true_negative'] + used_llms[llm]['false_negative']) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            if used_llms[llm]['true_positive'] + used_llms[llm]['false_positive'] != 0:
                Label(
                    item_frame,
                    text=f"Precision: {used_llms[llm]['true_positive'] / (used_llms[llm]['true_positive'] + used_llms[llm]['false_positive']) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            if used_llms[llm]['true_positive'] + used_llms[llm]['false_negative'] != 0:
                Label(
                    item_frame,
                    text=f"Recall: {used_llms[llm]['true_positive'] / (used_llms[llm]['true_positive'] + used_llms[llm]['false_negative']) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            if used_llms[llm]['false_positive'] + used_llms[llm]['true_negative'] != 0:
                Label(
                    item_frame,
                    text=f"Fallout: {used_llms[llm]['false_positive'] / (used_llms[llm]['false_positive'] + used_llms[llm]['true_negative']) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            Label(
                item_frame,
                text=f"Failed or pending: {used_llms[llm]['failed']}",
                font=("Arial", 10)
            ).pack()

            col += 1
            if col >= charts_per_row:
                col = 0
                row += 1


        # Bottom screen -------------------------------------------------------------------------------------------------------------
        print(Fore.BLUE + "Creating bottom screen..." + Style.RESET_ALL)
        charts_per_row = 3
        row = 0
        col = 0
        all_possible_techs = {}
        for x in true_positive:
            if x not in all_possible_techs:
                all_possible_techs[x] = {"true_positive": 0, "false_positive": 0, "true_negative": 0, "false_negative": 0}
            if true_positive[x] > 0:
                all_possible_techs[x]["true_positive"] += true_positive[x]

        for y in false_positive:
            if y not in all_possible_techs:
                all_possible_techs[y] = {"true_positive": 0, "false_positive": 0, "true_negative": 0, "false_negative": 0}
            if false_positive[y] > 0:
                all_possible_techs[y]["false_positive"] += false_positive[y]

        for z in false_negative:
            if z not in all_possible_techs:
                all_possible_techs[z] = {"true_positive": 0, "false_positive": 0, "true_negative": 0, "false_negative": 0}
            if false_negative[z] > 0:
                all_possible_techs[z]["false_negative"] += false_negative[z]

        for u in true_negative:
            if u not in all_possible_techs:
                all_possible_techs[u] = {"true_positive": 0, "false_positive": 0, "true_negative": 0, "false_negative": 0}
            if true_negative[u] > 0:
                all_possible_techs[u]["true_negative"] += true_negative[u]

        for obtec in all_possible_techs:
            item_frame = Frame(bottom_scrollable, bd=2, relief=RIDGE, padx=5, pady=5)
            item_frame.grid(row=row, column=col, padx=10, pady=10)

            # For dynamic titel size calculation
            min_size = 10
            max_size = 16
            length = len(str(obtec))
            size = int(max_size - length * 1.2)
            if size < min_size:
                size = min_size
            if size > max_size:
                size = max_size
            
            Label(item_frame, text=str(obtec), font=("Arial", size)).pack()

            len(obtec) / 2

            fig, ax = plt.subplots(figsize=(2, 2))
            wedges, texts, autotexts = ax.pie(
                [all_possible_techs[obtec]["true_positive"], all_possible_techs[obtec]["false_positive"], all_possible_techs[obtec]["true_negative"], all_possible_techs[obtec]["false_negative"]],
                autopct='%1.1f%%'
            )
            ax.axis('equal')

            ax.legend(
                wedges,
                ["True positive", "False positive", "True negative", "False negative"],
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
                text=f"True positive: {all_possible_techs[obtec]['true_positive']}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"False positive: {all_possible_techs[obtec]['false_positive']}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"True negative: {all_possible_techs[obtec]['true_negative']}",
                font=("Arial", 10)
            ).pack()

            Label(
                item_frame,
                text=f"False negative: {all_possible_techs[obtec]['false_negative']}",
                font=("Arial", 10)
            ).pack()


            if all_possible_techs[obtec]['true_positive'] + all_possible_techs[obtec]['false_positive'] + all_possible_techs[obtec]['true_negative'] + all_possible_techs[obtec]['false_negative'] != 0:
                Label(
                    item_frame,
                    text=f"Accuracy: {(all_possible_techs[obtec]['true_positive'] + all_possible_techs[obtec]['true_negative']) / (all_possible_techs[obtec]['true_positive'] + all_possible_techs[obtec]['false_positive'] + all_possible_techs[obtec]['true_negative'] + all_possible_techs[obtec]['false_negative']) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            if all_possible_techs[obtec]['true_positive'] + all_possible_techs[obtec]['false_positive'] != 0:
                Label(
                    item_frame,
                    text=f"Precision: {all_possible_techs[obtec]['true_positive'] / (all_possible_techs[obtec]['true_positive'] + all_possible_techs[obtec]['false_positive']) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            if all_possible_techs[obtec]['true_positive'] + all_possible_techs[obtec]['false_negative'] != 0:
                Label(
                    item_frame,
                    text=f"Recall: {all_possible_techs[obtec]['true_positive'] / (all_possible_techs[obtec]['true_positive'] + all_possible_techs[obtec]['false_negative']) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            if all_possible_techs[obtec]['false_positive'] + all_possible_techs[obtec]['true_negative'] != 0:
                Label(
                    item_frame,
                    text=f"Fallout: {all_possible_techs[obtec]['false_positive'] / (all_possible_techs[obtec]['false_positive'] + all_possible_techs[obtec]['true_negative']) * 100:.1f}%",
                    font=("Arial", 10)
                ).pack()

            if all_possible_techs[obtec]['true_positive'] == 0 and all_possible_techs[obtec]['false_negative'] and all_possible_techs[obtec]['true_negative'] == 0 and all_possible_techs[obtec]['false_positive'] == 0:
                Label(
                    item_frame,
                    text=f"Error",
                    font=("Arial", 10)
                ).pack()

            col += 1
            if col >= charts_per_row:
                col = 0
                row += 1