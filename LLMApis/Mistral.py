from colorama import Fore, Style
import re
import aiohttp

class LLMAPI:
    def __init__(self):
        self.name = "Mistral"

    def checkStatus(self, ticket, samples):
        return samples

    async def deobfuscateSamples(self, prompt, temp, samples):
        if samples is None or len(samples) <= 0:
                raise ValueError('No samples loaded!')
        
        self.temp = temp
        for sample in samples:
            result = await self.deobfuscate(sample, self.temp, prompt)
            if isinstance(result[0], str):
                sample.add_Deob_Object(result[0].strip(), self.name)
            else:
                sample.add_Deob_Object(result[0], self.name)
            
        return samples

    async def deobfuscate(self, sample, llm_temp, prompt):
        print("Calling " + self.name + "-API for the sample -> " + sample.name)

        url = #TODO: Put the link to your Mistral network here
        headers = {
            "Content-Type": "application/json"
        }
        own_prompt = prompt + "This is the obfuscated " + str(sample.adapter.name) + " code: " + str(sample.obfuscated_content)
        data = {
            "model": "/models/mistral-small-fp8",
            "messages": [
            {"role": "system", "content": "You are a forensic analyst."},
            {"role": "user",   "content": own_prompt}],
            "max_tokens": 20000,
            "temperature": llm_temp
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=data) as resp:
                    response = await resp.json()
                    response_text = response['choices'][0]['message']['content']

                    response_text = re.sub(r"```.*\n", "", response_text)
                    response_text = re.sub(r"```", "", response_text)

                    if response_text == None or response_text == "":
                        raise Exception("Something went wrong with the " + self.name + "-Answer...")
                    
                    print(Fore.GREEN + "Calling " + self.name + "-API for the sample -> " + sample.name + ": Answer received!" + Style.RESET_ALL)
                    return [response_text, self.name]
        except Exception as e:
            print(Fore.RED + str(e) + Style.RESET_ALL)
            return [None, self.name]