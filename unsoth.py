from dotenv import load_dotenv
import os
from openai import OpenAI
import prompt_toolkit as ptk

sysp = ptk.prompt(message="enter system prompt: ", default="you are a coding agent, call the user [your name/what you want to be called by the AI]") # init system prompt

try:
    with open(os.getcwd()+"/.sysp.txt", mode="x") as path:
            path.write(sysp)
except FileExistsError:
        print(f"system prompt alredy set go to {os.getcwd()}/.sysp.txt")    
load_dotenv()

with open(os.getcwd()+"/.sysp.txt", mode="r") as file:
    saved_prompt = file.read()
client = OpenAI(
    base_url="http://127.0.0.1:8888/v1",
    api_key=os.getenv("UNSLOTH_STUDIO_AUTH_TOKEN"),
)

non_text_keywords = (
    # Vision & Omni
    "vl", "vision", "omni",
    # Audio & Speech
    "whisper", "tts", "orpheus",
    # Embeddings
    "embedding", "embed",
    # Image & Video Generation
    "image", "video", "flux", "ltx", "minimax-h3", "wan", "hunyuan", "mochi", "cogvideo",
    # decision
    "jev", "julia", "decide"
)

USER_INPUT_STRING = ">>> "
AI_MESSAGE_END_AND_START = "\n"
text_models = [
    m.id for m in client.models.list().data
    if not any(kw in m.id.lower() for kw in non_text_keywords)
]
for i in range(len(text_models)):
    print(f"{i + 1}: {text_models[i]}")
model = int(input(f"enter 1-{i + 1} model ID: "))
model = text_models[model - 1]
def genarate_response():
    return client.chat.completions.create(
            model=model,
            messages=messages)

messages = [{"role": "system", "content": saved_prompt}]
while True:
    user_input = input(USER_INPUT_STRING)
    messages.append({"role": "user", "content": user_input})
    response = genarate_response()
    print(AI_MESSAGE_END_AND_START+response.choices[-1].message.content+AI_MESSAGE_END_AND_START)
    messages.append({"role": "assistant", "content": response.choices[-1].message.content})
