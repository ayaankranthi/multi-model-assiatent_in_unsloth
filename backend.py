from dotenv import load_dotenv
import os
import re
import base64
from openai import AsyncOpenAI, OpenAI
import prompt_toolkit as ptk
import os
import getpass

try:
    with open(os.getcwd()+"/.env", mode="r") as file:
        file.read()
except FileNotFoundError:
    url = input("enter API base URL: ")
    key = getpass.getpass("enter your API key: ")
    with open(os.getcwd()+"/.env", mode="w") as file:
        file.write(f"""
API_AUTH_TOKEN={key}
BASE_URL={url}
""")

def setup():
    global sysp
    global model
    global client
    global saved_prompt
    global AI_MESSAGE_END_AND_START
    global available_models
    global image_models
    global text_models
    global async_client
    global agent_history
    global codex_mode
    global base_system_prompt
    sysp = ptk.prompt(message="enter system prompt: ", default="""you are a coding agent, call the user \'[your name/what you want to be called by the AI]\' and you have accses to other models:
, use this format for model calls:
***{model}, {prompt}*** for video, \'**\' for image and \'*\' for audio""") # init system prompt

    try:
        with open(os.getcwd()+"/.sysp.txt", mode="x") as path:
                path.write(sysp)
    except FileExistsError:
            print(f"\nsystem prompt alredy set go to {os.getcwd()}/.sysp.txt\n")
    load_dotenv()

    with open(os.getcwd()+"/.sysp.txt", mode="r") as file:
        saved_prompt = file.read()
    base_system_prompt = saved_prompt.strip()
    client = OpenAI(
        base_url=os.getenv("BASE_URL"),
        api_key=os.getenv("API_AUTH_TOKEN"),
    )
    async_client = AsyncOpenAI(
        base_url=os.getenv("BASE_URL"),
        api_key=os.getenv("API_AUTH_TOKEN"),
    )
    agent_history = []
    codex_mode = False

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

    AI_MESSAGE_END_AND_START = "\n"
    available_models = [m.id for m in client.models.list().data]
    image_models = [
        model_id for model_id in available_models
        if any(keyword in model_id.lower() for keyword in (
            "image", "flux", "sd", "stable-diffusion", "diffusion"
        ))
    ]
    text_models = [
        model_id for model_id in available_models
        if not any(kw in model_id.lower() for kw in non_text_keywords)
    ]

    saved_prompt = _compose_system_prompt(base_system_prompt)

    for i in range(len(text_models)):
        print(f"{i + 1}: {text_models[i]}")
    model = int(input(f"enter 1-{i + 1} model ID: "))
    model = text_models[model - 1]

def genarate_response():
    return client.chat.completions.create(
            model=model,
            messages=messages)


def build_agent():
    """Build the PydanticAI agent and its media tools."""
    global agent
    try:
        from pydantic_ai import Agent, RunContext
        if codex_mode:
            from pydantic_ai.models.openai_codex import OpenAICodexModel
        else:
            from pydantic_ai.models.openai import OpenAIChatModel
            from pydantic_ai.providers.openai import OpenAIProvider
    except ImportError:
        agent = None
        return None

    if codex_mode:
        text_model = OpenAICodexModel(model)
    else:
        text_model = OpenAIChatModel(
            model,
            provider=OpenAIProvider(openai_client=async_client),
        )
    agent = Agent(
        text_model,
        system_prompt=saved_prompt,
        retries=1,
    )

    @agent.tool
    async def generate_image(ctx: RunContext[None], prompt: str, model_id: str = "") -> str:
        """Generate an image with an available image-capable model."""
        target_model = model_id.strip() or (image_models[0] if image_models else "")
        if not target_model:
            return "No image-capable model is available."
        return await call_specialized_model_async(target_model, prompt, "image")

    @agent.tool
    async def generate_audio(ctx: RunContext[None], prompt: str, model_id: str = "") -> str:
        """Ask an audio-capable model to handle the requested audio task."""
        target_model = model_id.strip() or "audio"
        return await call_specialized_model_async(target_model, prompt, "audio")

    @agent.tool
    async def generate_video(ctx: RunContext[None], prompt: str, model_id: str = "") -> str:
        """Ask a video-capable model to handle the requested video task."""
        target_model = model_id.strip() or "video"
        return await call_specialized_model_async(target_model, prompt, "video")

    return agent


async def call_specialized_model_async(target_model, prompt, media_type):
    """Async media call used by PydanticAI tools."""
    if media_type == "image":
        response = await async_client.images.generate(
            model=target_model.strip(),
            prompt=prompt.strip(),
        )
        image = response.data[0]
        image_url = getattr(image, "url", None)
        if image_url:
            return f"__IMAGE_URL__:{image_url}"
        image_base64 = getattr(image, "b64_json", None)
        if image_base64:
            return f"__IMAGE_DATA__:{image_base64}"
        return "Image model returned no image data."

    response = await async_client.chat.completions.create(
        model=target_model.strip(),
        messages=[{"role": "user", "content": prompt.strip()}],
    )
    return response.choices[-1].message.content or ""


def call_specialized_model(target_model, prompt, media_type):
    """Call a specialized model and return text or renderable image data."""
    # Some providers expose image models under a video-like name. If the
    # requested prompt explicitly asks for an image, use the image endpoint.
    if media_type == "video" and re.search(
        r"\b(image|photo|photograph|picture|illustration|render)\b",
        prompt,
        re.IGNORECASE,
    ):
        media_type = "image"

    if media_type == "image":
        response = client.images.generate(
            model=target_model.strip(),
            prompt=prompt.strip(),
        )
        image = response.data[0]
        image_url = getattr(image, "url", None)
        if image_url:
            return f"__IMAGE_URL__:{image_url}"

        image_base64 = getattr(image, "b64_json", None)
        if image_base64:
            # Flet can display a data URL directly.
            return f"__IMAGE_DATA__:{base64.b64encode(base64.b64decode(image_base64)).decode()}"

        return "Image model returned no image data."

    # Audio and video providers vary more widely, so retain the compatible
    # chat-completions route for those model types.
    response = client.chat.completions.create(
        model=target_model.strip(),
        messages=[{"role": "user", "content": prompt.strip()}],
    )
    return response.choices[-1].message.content or ""


def resolve_specialized_calls(text):
    """Execute model-call markers returned by the text model.

    Supported formats are documented in the system prompt:
    ***model, prompt*** for video, **model, prompt** for image, and
    *model, prompt* for audio.
    """
    call_pattern = re.compile(
        r"(?P<video>\*\*\*(?P<video_model>[^,\n]+),\s*(?P<video_prompt>.*?)\*\*\*)"
        r"|(?P<image>\*\*(?P<image_model>[^,\n]+),\s*(?P<image_prompt>.*?)\*\*)"
        r"|(?P<audio>\*(?P<audio_model>[^,\n]+),\s*(?P<audio_prompt>.*?)\*)",
        re.DOTALL,
    )

    def replace_call(match):
        media_type = "video" if match.group("video") else "image" if match.group("image") else "audio"
        target_model = match.group(f"{media_type}_model").strip()
        prompt = match.group(f"{media_type}_prompt").strip()
        try:
            result = call_specialized_model(target_model, prompt, media_type)
            return f"\n[{media_type} model: {target_model}]\n{result}\n"
        except Exception as error:
            return f"\n[{media_type} model error: {error}]\n"

    # One pass prevents markers inside a generated response from triggering
    # additional, unintended model calls.
    return call_pattern.sub(replace_call, text)


def _compose_system_prompt(base_prompt):
    """Add the current model catalog and media-routing instructions."""
    model_list = "\n\nAvailable model IDs:\n" + "\n".join(
        f"- {model_id}" for model_id in available_models
    )
    routing_rules = (
        "\n\nModel routing rules:\n"
        "- When the user requests an image, call the generate_image tool.\n"
        "- When the user requests audio, call the generate_audio tool.\n"
        "- When the user requests video, call the generate_video tool.\n"
        "- Use an exact model ID from the list above when a media tool needs one.\n"
        "- Do not claim that media generation is unavailable before trying the appropriate tool."
    )
    if image_models:
        routing_rules += "\nImage-capable models: " + ", ".join(image_models)
    return base_prompt.strip() + model_list + routing_rules


setup()
messages = [{"role": "system", "content": saved_prompt}]
agent = build_agent()


def select_model(model_id):
    """Select the text model used by the PydanticAI agent."""
    global model
    global agent
    global agent_history
    global codex_mode
    if model_id in text_models:
        codex_mode = False
        model = model_id
        agent_history = []
        agent = build_agent()


def configure_codex_model(model_id):
    """Use a model through PydanticAI's ChatGPT/Codex OAuth provider."""
    global model
    global codex_mode
    global agent_history
    global agent
    model = model_id.strip()
    codex_mode = True
    agent_history = []
    agent = build_agent()


def genarate_resopnse_with_exit(user_input):
    if not user_input in ["/bye", "/exit", "/quit"]:
            messages.append({"role": "user", "content": user_input})
            if agent is not None:
                result = agent.run_sync(user_input, message_history=agent_history)
                agent_history[:] = result.all_messages()
                response_text = result.output
            else:
                response = genarate_response()
                response_text = response.choices[-1].message.content or ""
                response_text = resolve_specialized_calls(response_text)

            # Fallback for models that refuse to emit the image-call marker.
            image_request = re.search(
                r"\b(generate|create|make|draw|render)\b.*\b(image|photo|picture|illustration)\b",
                user_input,
                re.IGNORECASE | re.DOTALL,
            )
            if image_request and image_models and "__IMAGE_" not in response_text:
                image_model = image_models[0]
                image_result = call_specialized_model(image_model, user_input, "image")
                response_text = f"[image model: {image_model}]\n{image_result}"

            messages.append({"role": "assistant", "content": response_text})
            response = AI_MESSAGE_END_AND_START+response_text+AI_MESSAGE_END_AND_START
    else:
        response = str(AI_MESSAGE_END_AND_START+f"bye, thanks for chating with {model} and happy coding.")
    return response
def get_models():
    """Return only models suitable for the main text chat dropdown."""
    return list(text_models)


def get_system_prompt():
    """Return the editable prompt, without generated model-routing text."""
    return base_system_prompt


def set_system_prompt(prompt):
    """Save and activate a new system prompt for future requests."""
    global base_system_prompt
    global saved_prompt
    global agent
    global agent_history

    prompt = prompt.strip()
    if not prompt:
        raise ValueError("System prompt cannot be empty.")
    with open(os.getcwd() + "/.sysp.txt", mode="w") as path:
        path.write(prompt + "\n")
    base_system_prompt = prompt
    saved_prompt = _compose_system_prompt(prompt)
    if "messages" in globals() and messages:
        messages[0] = {"role": "system", "content": saved_prompt}
    agent_history = []
    agent = build_agent()


def get_all_models():
    """Return every discovered model for specialized model routing."""
    return list(available_models)


def configure_api(base_url, api_key):
    """Replace the active API client and refresh the model catalog."""
    global client
    global available_models
    global image_models
    global text_models
    global async_client
    global agent
    global agent_history
    global codex_mode

    client = OpenAI(base_url=base_url.strip(), api_key=api_key.strip())
    async_client = AsyncOpenAI(base_url=base_url.strip(), api_key=api_key.strip())
    available_models = [m.id for m in client.models.list().data]
    image_models = [
        model_id for model_id in available_models
        if any(keyword in model_id.lower() for keyword in (
            "image", "flux", "sd", "stable-diffusion", "diffusion"
        ))
    ]
    text_models = [
        model_id for model_id in available_models
        if not any(kw in model_id.lower() for kw in (
            "vl", "vision", "omni", "whisper", "tts", "orpheus",
            "embedding", "embed", "image", "video", "flux", "ltx",
            "minimax-h3", "wan", "hunyuan", "mochi", "cogvideo",
            "jev", "julia", "decide"
        ))
    ]
    codex_mode = False
    agent_history = []
    if model not in text_models and text_models:
        select_model(text_models[0])
    else:
        agent = build_agent()
