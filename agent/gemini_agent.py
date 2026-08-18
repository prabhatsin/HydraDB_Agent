"""
The agent: a Gemini chat session wired to the HydraDB tools. We use manual
(not automatic) function calling — the model decides to call a tool, we
execute it ourselves and print a trace line, then feed the result back.
This makes the agentic memory interaction visible for a demo, and it's the
forward-compatible pattern (google-genai is deprecating direct-call AFC
in favor of driving it through the Chats module / manual loop).
"""
from google import genai
from google.genai import types
# types gives you the configuration objects (GenerateContentConfig, Part, etc.

import config
from agent.prompts import SYSTEM_PROMPT
from agent.tools import ALL_TOOLS

FUNCTION_MAP = {}
for fn in ALL_TOOLS:
    FUNCTION_MAP[fn.__name__] = fn

'''
Result: {"search_hydra": <the actual function>, "store_memory": <the actual function>, ...}.
Why needed: when Gemini says "call the tool named search_hydra", it sends you that name as 
a string. Python can't call a string — you need a way to turn the string "search_hydra" back 
into the real, callable function. That's all this dict does.
'''

#A safety limit — caps how many times the tool-calling loop can go back and forth with Gemini for one question

MAX_TOOL_HOPS = 6


class HydraAgent:

    # This runs once, when HydraAgent() is created in cli.py
    def __init__(self, verbose: bool = True):
        config.require_keys()
        self.client = genai.Client(api_key=config.GEMINI_API_KEY)
        self.verbose = verbose
        # this is what remembers conversation history across multiple questions, so your second question in cli.py still has context from the first.
        self.chat = self.client.chats.create(
            model=config.GEMINI_MODEL,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                tools=ALL_TOOLS,
                automatic_function_calling=types.AutomaticFunctionCallingConfig(
                    disable=True
                    # Disabling it is what makes the → search_hydra(...) trace lines visible.
                ),
            ),
        )

    def log(self, msg: str):
        if self.verbose:
            print(msg)

    # Looks up the tool by name, calls it with the given args, and safely returns its result 
    # (or an error) without crashing.
    def run_tool(self, name: str, args: dict):
        fn = FUNCTION_MAP.get(name)
        if fn is None:
            return {"error": f"unknown tool '{name}'"}
        self.log(f"  -> {name}({args})")
        try:
            return fn(**args)
        except Exception as e:
            self.log(f"  {name} failed: {e}")
            return {"error": str(e)}



        
    def ask(self, user_message: str) -> str:
        response = self.chat.send_message(user_message)

        hops = 0
        # Keep looping as long as Gemini is asking for a tool call, and we haven't hit the safety cap of 6 rounds.
        while getattr(response, "function_calls", None) and hops < MAX_TOOL_HOPS:
            function_response_parts = []
            for call in response.function_calls:
                result = self.run_tool(call.name, dict(call.args or {}))
                function_response_parts.append(
                    types.Part.from_function_response(
                        name=call.name,
                        response={"result": result},
                    )
                )
            response = self.chat.send_message(function_response_parts)
            hops += 1

        return response.text or "(no response)"

    '''
    
    In one sentence: it's a back-and-forth conversation between your code and Gemini — 
    "here's a tool result" / "I need another tool" / "here's a tool result" — repeated until 
    Gemini is satisfied and writes an actual answer.

    '''
