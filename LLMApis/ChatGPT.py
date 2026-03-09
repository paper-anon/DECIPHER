from openai import OpenAI
from colorama import Fore, Style
import os
import json
import tempfile
import re

class LLMAPI:
    def __init__(self):
        self.name = "gpt-4o-mini"
        current_dir = os.getcwd()
        path = current_dir + "/APIKeys/ChatGPT.key"
        self.endpoint = "/v1/chat/completions"

        with open(path, "r") as file:
            self.api_key = file.read()

        print("Key found: " + path)
        print(self.api_key)
        self.client = OpenAI(api_key=self.api_key)

    def checkStatus(self, ticket, samples):
        batch = self.client.batches.retrieve(ticket)
        print(batch)

        if batch.status == "completed":
            file_response = self.client.files.content(batch.output_file_id)
            response_json = [json.loads(line) for line in file_response.text.strip().split("\n")]
            for sample in samples:
                found_id = False
                for obj in response_json:
                    if obj["custom_id"] == str(sample.name).replace(".","_"):
                        deobj = next((deobinfo for deobinfo in sample.de_objects if deobinfo.used_LLM == self.name), None)

                        response_text = (obj["response"]["body"]["choices"][0]["message"]["content"])
                        response_text = re.sub(r"```.*\n", "", response_text)
                        response_text = re.sub(r"```", "", response_text)
        
                        deobj.deobfuscated_content = response_text.strip()
                        found_id = True
                        deobj.ticket = None
                        break

                if not found_id:
                    print(Fore.RED + "No matching ID found for: " + str(sample.name).replace(".","_") + Style.RESET_ALL)
                    

        elif batch.status == "expired" or batch.status == "cancelling" or batch.status == "cancelled" or batch.status == "failed":
            print(Fore.RED + "Ticket failed, expired, cancelling or cancelled!" + Style.RESET_ALL)

        return samples

    async def deobfuscateSamples(self, prompt, temp, samples):
        if samples == None or len(samples) <= 0:
            raise ValueError('No samples loaded!')

        with tempfile.NamedTemporaryFile(mode='w+', suffix='.jsonl', delete=False) as tmp_file:
            for sample in samples:
                own_prompt = prompt + " This is the obfuscated " + str(sample.adapter.name) + " code: " + str(sample.obfuscated_content)
                json.dump({"custom_id": "" + str(sample.name).replace(".","_") + "", "method": "POST", "url": self.endpoint, "body": {"model": "gpt-4o-mini", "messages": [{"role": "system", "content": "You are a forensic analyst."},{"role": "user", "content": own_prompt}], "temperature" : temp, "max_tokens": 16384}}, tmp_file)
                tmp_file.write('\n')
            tmp_file_path = tmp_file.name

        batch_input_file = self.client.files.create(
            file=open(tmp_file_path, "rb"),
            purpose="batch"
        )

        batch = self.client.batches.create(
            input_file_id=batch_input_file.id,
            endpoint=self.endpoint,
            completion_window="24h",
            metadata={
                "description": "sample analysis"
            }
        )

        print("Got following " + self.name + " batch id: " + batch.id)

        print(batch)

        for sample in samples:
            sample.add_Deob_Object(deobfuscated_content = None, used_LLM = self.name, complexity = None, still_functional = False, ticket = batch.id)

        return samples