class sample:
    def __init__(self, path, adapter, content, obfuscated_content = "", normal_level = 0, obfuscation_level = 0):
        self.name = path.split("/")[-1]
        self.path = path
        self.adapter = adapter
        self.content = content
        self.obfuscated_content = obfuscated_content
        self.normal_level = normal_level
        self.obfuscation_level = obfuscation_level
        self.de_objects = []

    def add_Deob_Object(self, deobfuscated_content = "", used_LLM = "", complexity = None, still_functional = None, ticket = None):
        self.de_objects.append(sample.deobinfo(deobfuscated_content, used_LLM, complexity, still_functional, ticket))

    class deobinfo:
        def __init__(self, deobfuscated_content, used_LLM, complexity, still_functional = False, ticket = None):
            self.deobfuscated_content = deobfuscated_content
            self.used_LLM = used_LLM
            self.complexity = complexity
            self.still_functional = still_functional
            self.ticket = ticket

    def save_object(self):
        def to_dict(obj):
            if hasattr(obj, "__dict__"):
                return {k: to_dict(v) for k, v in obj.__dict__.items()}
            elif isinstance(obj, list):
                return [to_dict(i) for i in obj]
            elif isinstance(obj, dict):
                return {k: to_dict(v) for k, v in obj.items()}
            else:
                return obj

        return to_dict(self)